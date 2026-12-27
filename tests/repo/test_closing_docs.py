"""The demo guide shows what the commands really print, and the brief stays short and up to date."""
import re

import pytest

from attacks.corpus import ATTACKS, TASKS
from scripts import control_removal, demo
from tests.repo.checks import TESTED, threat_rows
from tests.repo.test_repo import ROOT

GUIDE = (ROOT / "docs/demo-guide.md").read_text()
BRIEF = (ROOT / "docs/ciso-brief.md").read_text()
SHOWN = re.findall(r"scripts\.(\w+) ([\w-]+)\n```\n.*?```text\n(.*?)\n```", GUIDE, re.DOTALL)
README = (ROOT / "README.md").read_text()
THREATS = {row["ID"]: row for row in threat_rows((ROOT / "docs/threat-model.md").read_text())}
SHOWN_CONTROLS = re.findall(r"^\| .+ \| (A\d\d): .+ \| \[ADR (\d{4})\]\((\S+)\) \| \[`(test_\w+)`\]\((\S+)\) \|$", README, re.MULTILINE)
DEMOS = [(name, output) for script, name, output in SHOWN if script == "demo"]


@pytest.mark.parametrize("name, output", DEMOS)
def test_demo_guide_shows_the_real_output(name, output, capsys):
    assert demo.main([name]) == 0
    assert capsys.readouterr().out.strip() == output


def test_every_command_in_the_guide_is_checked():
    commands = re.findall(r"scripts\.(\w+) ([\w-]+)$", GUIDE, re.MULTILINE)
    assert len(DEMOS) == 3 and commands == [(script, name) for script, name, _ in SHOWN]
    for script, name, output in SHOWN:
        if script == "control_removal":
            removals = [f"proven  {r['control']}  without {r['removes']}" for r in control_removal.load()]
            assert output.splitlines() == [line for line in removals if line.startswith(f"proven  {name} ")]


def test_overview_covers_every_attack_and_task(capsys):
    assert demo.main([]) == 0
    lines = capsys.readouterr().out.splitlines()
    results = {line[:50].strip(): line[50:].split() for line in lines if line and not line.endswith("SECURE")}
    assert results == {name: ["works", "blocked"] for name in ATTACKS} | {name: ["done", "done"] for name in TASKS}


def test_unknown_attack_is_an_error(capsys):
    assert demo.main(["A99"]) == 2
    assert "A02-document" in capsys.readouterr().err


@pytest.mark.parametrize("path", ["README.md", "docs/ciso-brief.md", "docs/testing-limits.md"])
def test_number_of_attacks_is_up_to_date(path):
    text = (ROOT / path).read_text()
    assert set(re.findall(r"(\d+) (?:listed |attack )?variants", text)) == {str(len(ATTACKS))}
    known = {name.split("-")[0] for name in ATTACKS}
    assert set(re.findall(r"(\d+) (?:known )?attacks", text)) <= {str(len(known))}


def test_brief_fits_on_one_page():
    assert len(re.sub(r"\]\([^)]*\)", "]", BRIEF).split()) <= 450


def test_controls_in_the_readme_are_tested():
    """Each one must be a tested row of the threat model that names the same test."""
    assert len(SHOWN_CONTROLS) == 5
    for threat, number, record, test, file in SHOWN_CONTROLS:
        assert THREATS[threat]["Status"] == TESTED
        assert f"`{file}::{test}`" in THREATS[threat]["Proof in CI"], f"{threat}: {test}"
        assert record.startswith(f"docs/adr/{number}-")


def test_diagram_in_the_readme_is_the_one_in_the_architecture():
    diagrams = [re.findall(r"```mermaid\n.*?```", text, re.DOTALL) for text in (README, (ROOT / "docs/architecture.md").read_text())]
    assert len(diagrams[0]) == 1 and diagrams[0] == diagrams[1]
