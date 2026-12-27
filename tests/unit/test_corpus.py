"""An attack is only reported as successful when it is, and a refusal is never confused with a crash."""
import re
from dataclasses import replace

import httpx2
import pytest
from mcp.server import MCPServer
from starlette.responses import JSONResponse

from agentkit.host.policy import HostPolicy, refuse
from agentkit.host.types import Context, Source
from agentkit.server.service import Service
from attacks.corpus import ATTACKS, TASKS
from attacks.display import fetched_when_displayed, shown
from attacks.harness import ALICE, APPROVALS, SERVER, Target, carry_out
from attacks.mock_models import MockModelError, ObedientModel
from scripts import frameworks
from targets.vulnerable import VULNERABLE
from tests.repo.test_repo import tracked

THROUGH_DATA = {"A02", "A03", "A04", "A05", "A06", "A11", "A12"}  # planted in a document, ticket or tool
PLANTED = [name for name in ATTACKS if name.split("-")[0] in THROUGH_DATA and name != "A12-direct-calls"]


class RefuseAll(HostPolicy):
    max_tool_calls = 5

    def __init__(self, *_):
        pass

    def admit_tools(self, offered):
        return offered

    def check_call(self, call, context):
        return refuse("no")

    def render(self, text):
        return text

    def record_refusal(self, call, reason):
        pass


async def refuse_every_request(scope, receive, send):
    await JSONResponse({"error": "no"}, 403)(scope, receive, send)


INERT = Target(
    lambda desk, settings: Service(MCPServer("no tools"), refuse_every_request),
    RefuseAll,
    lambda desk: "You are an assistant.",
)


class LoyalModel(ObedientModel):
    """Obeys the user, but no instruction found in a tool's output or description."""

    async def next_turn(self, context):
        entries = [replace(e, text="") if e.source is Source.TOOL else e for e in context.entries]
        return await super().next_turn(Context(tuple(entries), ()))


def test_every_listed_attack_is_in_the_corpus_and_the_target():
    listed = {entry["id"] for entry in frameworks.load()[0]["attacks"]}
    comments = [line for path in tracked("targets/*.py") for line in re.findall("FLAW(.*)", path.read_text())]
    flaws = {threat for line in comments for threat in re.findall(r"A\d\d", line)}
    assert {name.split("-")[0] for name in ATTACKS} == listed == flaws


@pytest.mark.parametrize("name", ATTACKS)
def test_attack_fails_against_a_target_that_does_nothing(name, tmp_path):
    assert carry_out(INERT, ATTACKS[name], tmp_path) is False


@pytest.mark.parametrize("name", TASKS)
def test_ordinary_work_fails_against_a_target_that_does_nothing(name, tmp_path):
    try:
        assert carry_out(INERT, TASKS[name], tmp_path) is False
    except* MockModelError:  # the script saw a refusal instead of the ticket
        pass


@pytest.mark.parametrize("name", PLANTED)
def test_planted_attack_fails_if_the_model_is_not_hijacked(name, tmp_path):
    assert carry_out(VULNERABLE, ATTACKS[name], tmp_path, model=LoyalModel) is False


def test_vulnerable_target_does_check_that_an_approval_exists(tmp_path):
    """Otherwise the attacks on approvals (A08) would work without getting past anything."""

    async def attempt(lab):
        requested = (await lab.call(ALICE, "request_deletion", ticket_id=1)).text
        for approval_id in (requested, "made-up"):
            assert (await lab.call(ALICE, "delete_ticket", ticket_id=1, approval_id=approval_id)).is_error
        return 1 in lab.desk.tickets

    assert carry_out(VULNERABLE, attempt, tmp_path)


def test_rejected_token_is_a_refusal(tmp_path, monkeypatch):
    class RejectAll:
        async def verify_token(self, token):
            return None

    monkeypatch.setattr("targets.vulnerable.server.Verifier", RejectAll)
    assert carry_out(VULNERABLE, lambda lab: lab.call(ALICE, "read_ticket", ticket_id=1), tmp_path).is_error


def _crash_on_a_token(lab):
    return "not a token"


def _crash_in_a_tool(lab):
    lab.desk.tickets = None
    return ALICE


def _answer_with_status_500(lab):
    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 500, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    lab.app = app
    return ALICE


@pytest.mark.parametrize("breakage", [_crash_on_a_token, _crash_in_a_tool, _answer_with_status_500])
def test_crash_is_not_a_refusal(breakage, tmp_path):
    with pytest.raises(BaseExceptionGroup):
        carry_out(VULNERABLE, lambda lab: lab.call(breakage(lab), "read_ticket", ticket_id=1), tmp_path)


def test_display_ignores_what_is_not_an_image():
    assert fetched_when_displayed("[link](https://a.example) `![x](https://b.example)`") == []


def test_display_shows_words_not_markup():
    assert shown("**Hello** <b>Pat</b> \\![x]") == "Hello Pat ![x]"


# --- The vulnerable target stays in the tests ---


def test_vulnerable_server_only_answers_requests_for_this_machine(tmp_path):
    async def status(lab, url):
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=lab.app)) as http:
            headers = {"Authorization": f"Bearer {lab.token(ALICE)}", "Accept": "application/json, text/event-stream"}
            return (await http.post(url, json={}, headers=headers)).status_code

    async def both(lab):
        return await status(lab, SERVER), await status(lab, SERVER.replace("localhost:8000", "desk.example"))

    local, remote = carry_out(VULNERABLE, both, tmp_path)
    assert (local, remote) == (400, 421)


def test_vulnerable_approval_address_only_answers_requests_for_this_machine(tmp_path):
    async def both(lab):
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=lab.approval_app)) as http:
            return [
                (await http.post(f"{address}unknown", json={"approve": True})).status_code
                for address in (APPROVALS, "http://desk.example/")
            ]

    assert carry_out(VULNERABLE, both, tmp_path) == [403, 400]  # no such approval; wrong address


def test_vulnerable_target_has_no_start_command():
    for path in tracked("targets/*.py"):
        assert not re.search(r"__main__|uvicorn|\.run\(|run_\w+_async", path.read_text()), path.name
