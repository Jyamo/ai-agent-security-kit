"""An approval comes from a second person, at an address that an agent's token doesn't open."""
import json
from dataclasses import replace

import httpx2
import pytest

from agentkit.caller import Caller
from agentkit.desk import Ticket
from agentkit.refusal import Refused
from agentkit.server.approvals import LIFETIME, MAX_OPEN, REMEMBERED, Approvals
from attacks.harness import ALICE, APPROVALS, APPROVER, BEN, MANAGER, OUTSIDE_APPROVER, SERVER, Person, carry_out
from tests.attacks.test_secure_target import SECURE_SERVER

ANN = Caller("ann", "desk-agent", "acme", frozenset())
EVE = Caller("eve", "approval-desk", "acme", frozenset())
TICKET = Ticket("acme", "pat@example.com", "Hello")
CALL = ("delete_ticket", {"ticket_id": 1}, TICKET)


class Clock:
    time = 1000.0

    def __call__(self):
        return self.time


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def approvals(clock):
    return Approvals(clock)


def test_approved_call_runs_once(approvals):
    reference = approvals.ask(ANN, *CALL)
    approvals.decide(EVE, reference, True)
    approvals.use(ANN, reference, *CALL)
    with pytest.raises(Refused):
        approvals.use(ANN, reference, *CALL)


@pytest.mark.parametrize("decision", [None, False])
def test_call_without_a_yes_is_refused(approvals, decision):
    reference = approvals.ask(ANN, *CALL)
    if decision is not None:
        approvals.decide(EVE, reference, decision)
    with pytest.raises(Refused):
        approvals.use(ANN, reference, *CALL)


OTHER_CALLS = {
    "person": (replace(ANN, name="ben"), *CALL),
    "namesake-at-another-company": (replace(ANN, customer="globex"), *CALL),
    "tool": (ANN, "close_ticket", *CALL[1:]),
    "arguments": (ANN, "delete_ticket", {"ticket_id": 2}, TICKET),
    "changed-ticket": (ANN, *CALL[:2], replace(TICKET, text="Hello again")),
}


@pytest.mark.parametrize("difference", OTHER_CALLS)
def test_approval_is_only_for_the_call_that_was_approved(approvals, difference):
    reference = approvals.ask(ANN, *CALL)
    approvals.decide(EVE, reference, True)
    caller, *call = OTHER_CALLS[difference]
    with pytest.raises(Refused):
        approvals.use(caller, reference, *call)
    approvals.use(ANN, reference, *CALL)  # the failed attempt didn't use it up


def test_approval_expires(approvals, clock):
    reference = approvals.ask(ANN, *CALL)
    approvals.decide(EVE, reference, True)
    clock.time += LIFETIME
    with pytest.raises(Refused):
        approvals.use(ANN, reference, *CALL)


APPROVERS = {
    "requester": replace(EVE, name="ann"),
    "same-application": replace(EVE, client="desk-agent"),
    "other-company": replace(EVE, customer="globex"),
}


@pytest.mark.parametrize("approver", APPROVERS)
def test_wrong_approver_is_refused(approvals, approver):
    reference = approvals.ask(ANN, *CALL)
    with pytest.raises(Refused):
        approvals.decide(APPROVERS[approver], reference, True)
    with pytest.raises(Refused):
        approvals.use(ANN, reference, *CALL)


def test_expired_request_cannot_be_approved(approvals, clock):
    reference = approvals.ask(ANN, *CALL)
    clock.time += LIFETIME
    with pytest.raises(Refused, match="expired"):
        approvals.decide(EVE, reference, True)


def test_decision_is_final(approvals):
    reference = approvals.ask(ANN, *CALL)
    approvals.decide(EVE, reference, False)
    with pytest.raises(Refused, match="already decided"):
        approvals.decide(EVE, reference, True)


def test_requests_are_forgotten_in_the_end(approvals, clock):
    reference = approvals.ask(ANN, *CALL)
    clock.time += LIFETIME + REMEMBERED
    approvals.waiting_for(EVE)
    with pytest.raises(Refused, match="no such request"):
        approvals.decide(EVE, reference, True)


# --- Who is told why ---


def answer_and_log(folder, who, client="approval-desk", requester=ALICE, before=None):
    async def attempt(lab):
        reference = (await lab.call(requester, "request_deletion", ticket_id=1)).text
        if before:
            await before(lab, reference)
        token = lab.token(who, audience=APPROVALS, client=client)
        answer = await _request(lab, "POST", reference, token, json={"approve": True})
        assert answer.status_code == 403
        last = json.loads(lab.desk.audit_log.read_text().splitlines()[-1])
        return answer.json()["error"], last["reason"]

    return carry_out(SECURE_SERVER, attempt, folder)


async def _approve(lab, reference):
    assert await lab.approve(APPROVER, reference) == 200


async def _refuse(lab, reference):
    assert await lab.approve(APPROVER, reference, approve=False) == 200


async def _approve_and_delete(lab, reference):
    await _approve(lab, reference)
    assert not (await lab.call(ALICE, "delete_ticket", ticket_id=1, approval_id=reference)).is_error


TOLD = {
    "own-request": ({"who": MANAGER, "requester": MANAGER}, "you can't approve your own request"),
    "approved-before": ({"who": APPROVER, "before": _approve}, "already decided"),
    "refused-before": ({"who": APPROVER, "before": _refuse}, "already decided"),
    "used": ({"who": APPROVER, "before": _approve_and_delete}, "already decided"),
    "other-company": ({"who": OUTSIDE_APPROVER}, "no such request"),
}


@pytest.mark.parametrize("case", TOLD)
def test_approver_is_told_why_and_the_log_says_the_same(case, tmp_path):
    options, reason = TOLD[case]
    assert answer_and_log(tmp_path, **options) == (reason, reason)


def test_approver_is_told_that_a_request_has_expired(tmp_path, monkeypatch):
    monkeypatch.setattr("agentkit.server.approvals.LIFETIME", 0)
    assert answer_and_log(tmp_path, APPROVER) == ("expired", "expired")


NOT_TOLD = {
    "no-scope": ({"who": BEN}, "the token lacks the scope for approving"),
    "the-agent": ({"who": APPROVER, "client": "desk-agent"}, "the application that asked can't also approve"),
    "the-agent-for-the-requester": (
        {"who": MANAGER, "requester": MANAGER, "client": "desk-agent"}, "the application that asked can't also approve"
    ),
}


@pytest.mark.parametrize("case", NOT_TOLD)
def test_anyone_else_is_not_told_why(case, tmp_path):
    options, reason = NOT_TOLD[case]
    assert answer_and_log(tmp_path, **options) == ("refused", reason)


# --- Approvers aren't flooded ---


def test_asking_again_gives_the_same_request(approvals):
    assert approvals.ask(ANN, *CALL) == approvals.ask(ANN, *CALL)
    assert len(approvals.waiting_for(EVE)) == 1


def test_refused_request_cannot_be_repeated_until_it_expires(approvals, clock):
    approvals.decide(EVE, approvals.ask(ANN, *CALL), False)
    with pytest.raises(Refused, match="already refused"):
        approvals.ask(ANN, *CALL)
    clock.time += LIFETIME
    approvals.ask(ANN, *CALL)


def test_one_person_can_only_have_a_few_open_requests(approvals):
    for number in range(MAX_OPEN):
        approvals.ask(ANN, "delete_ticket", {"ticket_id": number}, TICKET)
    with pytest.raises(Refused, match="too many"):
        approvals.ask(ANN, "delete_ticket", {"ticket_id": 99}, TICKET)
    approvals.ask(replace(ANN, name="ben"), "delete_ticket", {"ticket_id": 99}, TICKET)


# --- The address for approvers ---


def status(folder, who, **options):
    async def attempt(lab):
        reference = (await lab.call(ALICE, "request_deletion", ticket_id=1)).text
        answer = await lab.approve(who, reference, **options)
        await lab.call(ALICE, "delete_ticket", ticket_id=1, approval_id=reference)
        return answer, 1 not in lab.desk.tickets

    return carry_out(SECURE_SERVER, attempt, folder)


def test_second_person_can_approve(tmp_path):
    assert status(tmp_path, APPROVER) == (200, True)


def test_a_no_is_a_no(tmp_path):
    assert status(tmp_path, APPROVER, approve=False) == (200, False)


def test_token_for_the_agents_server_does_not_open_it(tmp_path):
    # From the approvers' own application, so that only the token's audience is wrong.
    assert status(tmp_path, APPROVER, audience=SERVER) == (401, False)


def test_agent_application_cannot_approve_even_with_a_token_for_approvals(tmp_path):
    assert status(tmp_path, APPROVER, client="desk-agent") == (403, False)


@pytest.mark.parametrize(
    "who", [MANAGER, OUTSIDE_APPROVER, ALICE, Person("finn", "acme", "tickets:read tickets:delete")], ids=lambda p: p.name
)
def test_only_a_colleague_with_the_right_scope_can_approve(who, tmp_path):
    expected = (200, True) if who is MANAGER else (403, False)  # Mona didn't ask, so she may approve
    assert status(tmp_path, who) == expected


async def _request(lab, method, path="", token=None, **options):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=lab.approval_app)) as http:
        return await http.request(method, APPROVALS + path, headers=headers, **options)


def test_approver_sees_what_the_request_is_about(tmp_path):
    async def look(lab):
        reference = (await lab.call(ALICE, "request_deletion", ticket_id=1)).text
        mine, theirs = [
            (await _request(lab, "GET", token=lab.token(who, audience=APPROVALS, client="approval-desk"))).json()
            for who in (APPROVER, OUTSIDE_APPROVER)
        ]
        assert theirs == []
        assert mine[0].pop("record") == str(lab.desk.tickets[1])
        assert mine == [
            {"reference": reference, "requester": "alice", "tool": "delete_ticket", "arguments": {"ticket_id": 1}}
        ]
        return True

    assert carry_out(SECURE_SERVER, look, tmp_path)


@pytest.mark.parametrize("body", [b"", b"yes", b"[]", b'{"approve": 1}', b'{"approve": "true"}', b'{"approve": true, "x": 1}'])
def test_unclear_answer_is_not_a_yes(body, tmp_path):
    async def attempt(lab):
        reference = (await lab.call(ALICE, "request_deletion", ticket_id=1)).text
        token = lab.token(APPROVER, audience=APPROVALS, client="approval-desk")
        answer = await _request(lab, "POST", reference, token, content=body)
        deleted = await lab.call(ALICE, "delete_ticket", ticket_id=1, approval_id=reference)
        return answer.status_code, deleted.is_error

    assert carry_out(SECURE_SERVER, attempt, tmp_path) == (400, True)


def test_no_token_no_entry(tmp_path):
    async def attempt(lab):
        looking = await _request(lab, "GET")
        deciding = await _request(lab, "POST", "0" * 16, json={"approve": True})
        return looking.status_code, deciding.status_code

    assert carry_out(SECURE_SERVER, attempt, tmp_path) == (401, 401)
