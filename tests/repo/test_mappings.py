"""Every attack is mapped to real framework entries, and a wrong mapping is noticed."""
import io
import urllib.error
from pathlib import Path

import pytest
import yaml

from scripts import frameworks
from tests.repo import checks
from tests.repo.mapping_checks import manifest_problems

ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / "attacks/manifest.yaml").read_text()
MANIFEST, PINNED = frameworks.load()
THREATS = checks.threat_rows((ROOT / "docs/threat-model.md").read_text())
ATTACK_IDS = {row["ID"] for row in THREATS if row["ID"].startswith("A")}


def test_every_attack_is_mapped_to_real_entries():
    assert manifest_problems(MANIFEST, PINNED, ATTACK_IDS) == []


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("AML.T0068", "AML.T0057", "is not in atlas 2026.12"),  # an ID that ATLAS has withdrawn
        ("AML.T0068", "AML.T9999", "is not in atlas 2026.12"),
        ('"LLM06:2026"', '"LLM10:2025"', "is not in owasp_llm 2026"),
        ("ASI04", "ASI11", "is not in owasp_agentic 2026"),
        ("name: LLM Prompt Obfuscation", "name: Prompt Obfuscation", "is called"),
        ("why: The attacker is the user and types the instruction", "why: ", "needs id, name and why"),
        ("none: No entry covers how", "reason: No entry covers how", "needs a reason"),
        ("  - id: A15", "  - id: A14", "listed twice"),
        ("  - id: A15", "  - id: A16", "both the attack list and the threat model"),
        ("    effect: A file outside the allowed folder is returned\n", "", "exactly these fields"),
        ("  ASI05: No tool runs code or shell commands\n", "", "neither used nor listed"),
        ("  ASI05: No tool runs code", "  ASI02: No tool runs code", "must not be listed"),
    ],
)
def test_wrong_mapping_is_caught(old, new, message):
    assert old in TEXT, f"the edit no longer applies: {old!r}"
    problems = manifest_problems(yaml.safe_load(TEXT.replace(old, new, 1)), PINNED, ATTACK_IDS)
    assert any(message in problem for problem in problems), problems


def test_mapping_document_is_up_to_date():
    """If this fails, run: python -m scripts.frameworks render"""
    assert frameworks.DOCUMENT.read_text() == frameworks.render(MANIFEST, PINNED)


def test_pinned_lists_are_complete():
    assert len(PINNED["owasp_llm"]["entries"]) == 10
    assert len(PINNED["owasp_agentic"]["entries"]) == 10
    assert len(PINNED["atlas"]["entries"]) == 240  # 141 techniques and 99 sub-techniques


def test_removed_or_renamed_upstream_entry_is_reported():
    pinned = {"T1": "One", "T2": "Two", "T3": "Three"}
    latest = {"T1": "One", "T2": "Zwei"}
    assert frameworks.changed_entries({"T1", "T2"}, pinned, latest) == ["T2: 'Two' is now 'Zwei'"]
    assert frameworks.changed_entries({"T1", "T3"}, pinned, latest) == ["T3: 'Three' is now 'removed'"]


@pytest.mark.parametrize(
    "codes, calls, succeeds",
    [([503, 503], 3, True), ([503] * 4, 4, False), ([404], 1, False)],
)
def test_only_server_errors_are_retried(monkeypatch, codes, calls, succeeds):
    made, pending = [], list(codes)

    def urlopen(url, timeout):
        made.append(url)
        if pending:
            raise urllib.error.HTTPError(url, pending.pop(0), "", {}, None)
        return io.BytesIO(b"content")

    monkeypatch.setattr(frameworks.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(frameworks.time, "sleep", lambda seconds: None)
    if succeeds:
        assert frameworks.fetch("https://example.com") == b"content"
    else:
        with pytest.raises(urllib.error.HTTPError):
            frameworks.fetch("https://example.com")
    assert len(made) == calls
