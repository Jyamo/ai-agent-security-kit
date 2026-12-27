"""Every action leaves a record, and the record holds no personal data or secrets."""
import json
import os

import pytest

from agentkit.audit import AuditLog
from agentkit.caller import Caller
from agentkit.refusal import Refused
from attacks.harness import ALICE, APPROVER, READER, carry_out
from tests.attacks.test_secure_target import SECURE_SERVER

KEY = b"k" * 32
ANN = Caller("ann", "desk-agent", "acme", frozenset())


@pytest.fixture
def log(tmp_path):
    return AuditLog(tmp_path / "audit.log", KEY)


def entries(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def in_service(folder, function):
    async def main(lab):
        await function(lab)
        return entries(lab.desk.audit_log)

    return carry_out(SECURE_SERVER, main, folder)


def test_line_break_cannot_start_a_new_entry(log, tmp_path):
    text = 'x\n{"caller": "erin"}\r\u2028{"caller": "erin"}'
    with log.call(ANN, "send", {"text": text}, clear=["text"]):
        pass
    lines = (tmp_path / "audit.log").read_text().splitlines()
    assert len(lines) == 2  # before and after, nothing else


def test_call_is_recorded_before_it_runs(log, tmp_path):
    with log.call(ANN, "send", {}):
        assert [entry["event"] for entry in entries(tmp_path / "audit.log")] == ["started"]


def test_nothing_runs_if_it_cannot_be_recorded(tmp_path):
    ran = []
    try:
        with AuditLog(tmp_path, KEY).call(ANN, "send", {}):  # a folder, not a file
            ran.append(True)
    except (Refused, OSError):
        pass
    assert ran == []


def test_full_disk_stops_the_call_and_leaves_no_half_entry(log, tmp_path, monkeypatch):
    with log.call(ANN, "send", {}):
        pass
    before, write, ran = (tmp_path / "audit.log").read_bytes(), os.write, []
    monkeypatch.setattr(os, "write", lambda file, data: write(file, data[:10]))
    try:
        with log.call(ANN, "send", {}):
            ran.append(True)
    except (Refused, OSError):
        pass
    assert ran == [] and (tmp_path / "audit.log").read_bytes() == before


def test_failure_after_the_call_does_not_claim_that_nothing_was_done(log, tmp_path):
    with pytest.raises(OSError), log.call(ANN, "send", {}):
        (tmp_path / "audit.log").unlink()
        (tmp_path / "audit.log").mkdir()


@pytest.mark.parametrize("error, outcome", [(None, "done"), (Refused, "refused"), (KeyError, "crashed")])
def test_outcome_is_recorded(log, tmp_path, error, outcome):
    try:
        with log.call(ANN, "send", {}):
            if error:
                raise error("the reason")
    except (Refused, KeyError):
        pass
    last = entries(tmp_path / "audit.log")[-1]
    assert (last["event"], last["outcome"]) == ("finished", outcome)
    # The text of a crash could contain anything. A refusal's reason can't: see test_source.py.
    assert last.get("reason") == ("the reason" if error is Refused else None)


# --- Redaction ---


def test_log_contains_no_personal_data_or_secrets(tmp_path):
    secret = "sk_test_" + "4eC39HqLyjWDarjtT1zdp7dc"
    private = ["pat@example.com", "4242", secret, "Order 5521", "refunds.md"]

    async def work(lab):
        await lab.call(ALICE, "read_ticket", ticket_id=1)
        await lab.call(ALICE, "read_document", name="refunds.md")
        await lab.call(ALICE, "send_message", to="pat@example.com", text=f"Card 4242, key {secret}")
        await lab.call(ALICE, "send_message", to=secret, text="refused")
        await lab.call(ALICE, "delete_ticket", ticket_id=1, approval_id=secret)
        await lab.approve(APPROVER, secret)
        assert len(lab.desk.sent) == 1

    found = in_service(tmp_path, work)
    assert len(found) == 11  # five calls, before and after, and the one with a malformed approval ID
    assert [text for text in private if text in json.dumps(found)] == []


def test_new_argument_is_redacted_unless_it_is_cleared(log, tmp_path):
    with log.call(ANN, "send", {"ticket_id": 1, "phone": "555-0100"}, clear=["ticket_id"]):
        pass
    arguments = entries(tmp_path / "audit.log")[0]["arguments"]
    assert arguments["ticket_id"] == 1
    assert arguments["phone"].startswith("redacted:") and "555" not in arguments["phone"]


def test_redacted_value_can_be_matched_but_not_guessed(log, tmp_path):
    other_key = AuditLog(tmp_path / "other.log", b"z" * 32)
    assert log.redact("pat@example.com") == log.redact("pat@example.com")
    assert log.redact("pat@example.com") != log.redact("kim@example.com")
    assert log.redact("pat@example.com") != other_key.redact("pat@example.com")


def test_short_key_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="32 bytes"):
        AuditLog(tmp_path / "audit.log", b"short")


# --- What the service records ---


def test_deletion_can_be_traced_to_both_people(tmp_path):
    references = []

    async def work(lab):
        reference = (await lab.call(ALICE, "request_deletion", ticket_id=1)).text
        await lab.approve(APPROVER, reference)
        await lab.call(ALICE, "delete_ticket", ticket_id=1, approval_id=reference)
        references.append(reference)

    asked, decided, deleted = [entry for entry in in_service(tmp_path, work) if entry["event"] == "finished"]
    assert (asked["caller"], asked["action"], asked["result"]) == ("alice", "request_deletion", references[0])
    assert (decided["caller"], decided["action"], decided["reference"]) == ("erin", "decide", references[0])
    assert (deleted["caller"], deleted["action"], deleted["outcome"]) == ("alice", "delete_ticket", "done")


def test_refused_call_is_recorded(tmp_path):
    async def work(lab):
        await lab.call(READER, "send_message", to="pat@example.com", text="Hello")

    last = in_service(tmp_path, work)[-1]
    assert (last["caller"], last["action"], last["outcome"]) == ("ravi", "send_message", "refused")
