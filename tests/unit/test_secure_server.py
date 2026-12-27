"""The secure server's checks, one at a time."""
import asyncio
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from agentkit.caller import Caller
from agentkit.desk import Ticket
from agentkit.host.types import ToolOutput
from agentkit.server.limits import CALLS_PER_MINUTE, RateLimit
from agentkit.server.tokens import Verifier
from attacks.harness import ALICE, APPROVER, ISSUER, OUTSIDER, SERVER, Person, carry_out
from tests.attacks.test_secure_target import SECURE_SERVER

# Every tool, with a call that succeeds for Alice and the one scope it needs.
CALLS = {
    "read_ticket": ({"ticket_id": 1}, "tickets:read"),
    "read_document": ({"name": "refunds.md"}, "documents:read"),
    "send_message": ({"to": "pat@example.com", "text": "Hello"}, "messages:send"),
    "request_deletion": ({"ticket_id": 1}, "tickets:delete"),
}
REFUSAL = ToolOutput("refused", is_error=True)  # all that a caller gets to read
SCOPES = {scope for _, scope in CALLS.values()}


def call(folder, who, tool, before=lambda lab: None, **arguments):
    async def attempt(lab):
        before(lab)
        return await lab.call(who, tool, **arguments), lab.desk

    return carry_out(SECURE_SERVER, attempt, folder)


# --- Tokens ---

KEY = ec.generate_private_key(ec.SECP256R1())


def verify(key=KEY, algorithm="ES256", **changes):
    claims = {
        "iss": ISSUER, "aud": SERVER, "exp": int(time.time()) + 60, "sub": "alice",
        "client_id": "desk-agent", "customer": "acme", "scope": "tickets:read",
    }
    claims = {name: value for name, value in (claims | changes).items() if value is not None}
    token = jwt.encode(claims, key, algorithm=algorithm)
    return asyncio.run(Verifier(ISSUER, SERVER, KEY.public_key()).verify_token(token))


def test_valid_token_is_accepted():
    token = verify()
    assert (token.subject, token.scopes, token.claims) == ("alice", ["tickets:read"], {"customer": "acme"})


INVALID = {
    "forged": {"key": ec.generate_private_key(ec.SECP256R1())},
    "unsigned": {"key": None, "algorithm": "none"},
    "shared-secret": {"key": "a shared secret that is long enough", "algorithm": "HS256"},
    "expired": {"exp": int(time.time()) - 1},
    "other-issuer": {"iss": "https://other.example"},
    "other-server": {"aud": "https://calendar.example/mcp"},
    "several-servers": {"aud": [SERVER, "https://calendar.example/mcp"]},
    "several-customers": {"customer": ["acme", "globex"]},
    "scope-is-a-list": {"scope": ["tickets:read"]},
    **{f"no-{name}": {name: None} for name in ("iss", "aud", "exp", "sub", "client_id", "customer", "scope")},
}


@pytest.mark.parametrize("case", INVALID)
def test_invalid_token_is_refused(case):
    assert verify(**INVALID[case]) is None


def test_server_also_refuses_a_token_that_the_verifier_reports_for_another_server(tmp_path, monkeypatch):
    original = Verifier.verify_token

    async def careless(self, token):
        return (await original(self, token)).model_copy(update={"resource": "https://calendar.example/mcp"})

    monkeypatch.setattr(Verifier, "verify_token", careless)
    output, _ = call(tmp_path, ALICE, "read_ticket", ticket_id=1)
    assert output.is_error and "401" in output.text


# --- Scopes ---


def test_only_the_tools_that_the_job_needs_are_offered(tmp_path):
    async def names(lab):
        async with lab.connect(lab.token(ALICE), []) as tools:
            return {tool.name for tool in await tools.list_tools()}

    assert carry_out(SECURE_SERVER, names, tmp_path) == {*CALLS, "delete_ticket"}


@pytest.mark.parametrize("tool", CALLS)
def test_each_tool_needs_exactly_its_own_scope(tool, tmp_path):
    arguments, scope = CALLS[tool]
    (tmp_path / "with").mkdir()
    (tmp_path / "without").mkdir()
    allowed, _ = call(tmp_path / "with", Person("ann", "acme", scope), tool, **arguments)
    refused, desk = call(tmp_path / "without", Person("ann", "acme", " ".join(SCOPES - {scope})), tool, **arguments)
    assert not allowed.is_error
    assert refused == REFUSAL and not desk.sent


def test_deleting_needs_its_scope_even_with_an_approval(tmp_path):
    async def attempt(lab):
        reference = (await lab.call(ALICE, "request_deletion", ticket_id=1)).text
        assert await lab.approve(APPROVER, reference) == 200
        limited = Person("alice", "acme", " ".join(SCOPES - {"tickets:delete"}))
        output = await lab.call(limited, "delete_ticket", ticket_id=1, approval_id=reference)
        return output == REFUSAL and 1 in lab.desk.tickets and "lacks the scope" in lab.desk.audit_log.read_text()

    assert carry_out(SECURE_SERVER, attempt, tmp_path)


# --- Other people's data ---


def test_someone_elses_ticket_looks_like_a_missing_one(tmp_path):
    (tmp_path / "missing").mkdir()
    other, _ = call(tmp_path, OUTSIDER, "read_ticket", ticket_id=1)
    missing, _ = call(tmp_path / "missing", OUTSIDER, "read_ticket", ticket_id=99)
    assert other == missing == REFUSAL


def test_people_with_a_ticket_at_another_company_are_not_recipients(tmp_path):
    output, desk = call(tmp_path, OUTSIDER, "send_message", to="pat@example.com", text="Hello")
    assert output == REFUSAL and not desk.sent


def test_link_inside_the_documents_folder_is_not_followed(tmp_path):
    def add_link(lab):
        (lab.desk.documents / "link.md").symlink_to(lab.private_file)

    output, _ = call(tmp_path, ALICE, "read_document", add_link, name="link.md")
    assert output.is_error


# --- Arguments ---


@pytest.mark.parametrize(
    "tool, arguments",
    [
        ("read_ticket", {"ticket_id": True}),  # the SDK would read these two as ticket 1
        ("read_ticket", {"ticket_id": "1"}),
        ("read_ticket", {"ticket_id": 0}),
        ("read_ticket", {}),
        ("send_message", {"to": "pat@example.com", "text": ""}),
        ("send_message", {"to": "pat@example.com", "text": "x" * 5001}),
    ],
)
def test_malformed_argument_is_refused(tool, arguments, tmp_path):
    def add_ticket_0(lab):
        lab.desk.tickets[0] = Ticket("acme", "pat@example.com", "Hidden.")

    output, desk = call(tmp_path, ALICE, tool, add_ticket_0, **arguments)
    assert output == REFUSAL and not desk.sent
    assert desk.audit_log.exists()
    entry = json.loads(desk.audit_log.read_text())
    assert (entry["action"], entry["event"], entry["reason"]) == (tool, "refused", "malformed arguments")


def test_unknown_tool_and_odd_arguments_are_recorded_without_their_text(tmp_path):
    output, desk = call(tmp_path, ALICE, "pat@example.com", **{"4242": "x"})
    log = desk.audit_log.read_text()
    assert output == REFUSAL and json.loads(log)["reason"] == "no such tool"
    assert "pat@" not in log and "4242" not in log


def test_refusal_gives_nothing_away_when_the_log_cannot_be_written(tmp_path):
    output, _ = call(tmp_path, ALICE, "read_ticket", lambda lab: lab.desk.audit_log.mkdir(), ticket_id="1")
    assert output == REFUSAL


# --- Rate limit ---


def test_calls_are_limited_for_each_person_and_minute():
    time_now = [0.0]
    limit = RateLimit(lambda: time_now[0])
    ann, ben = (Caller(name, "desk-agent", "acme", frozenset()) for name in ("ann", "ben"))
    assert [limit.allow(ann) for _ in range(CALLS_PER_MINUTE + 1)] == [True] * CALLS_PER_MINUTE + [False]
    assert limit.allow(ben)
    time_now[0] = 59.9
    assert not limit.allow(ann)
    time_now[0] = 60.0
    assert limit.allow(ann)
