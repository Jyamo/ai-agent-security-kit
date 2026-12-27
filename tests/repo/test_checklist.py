"""The intake checklist is complete, and its worked example and crosswalk follow it."""
import json
from itertools import product

import pytest

from tests.repo import checklist_checks as checks
from tests.repo.checks import TEST_REFERENCE
from tests.repo.test_repo import ROOT, edited, read_test_file

CHECKLIST = (ROOT / "checklist/README.md").read_text()
EXAMPLE = (ROOT / "checklist/worked-example.md").read_text()
CROSSWALK = (ROOT / "checklist/crosswalk.md").read_text()
NIST = json.loads((ROOT / "mappings/nist-ai-rmf-1.0.json").read_text())
ISO = json.loads((ROOT / "mappings/iso-iec-42001-2023.json").read_text())


def test_checklist_is_well_formed():
    assert checks.question_problems(CHECKLIST) == []


@pytest.mark.parametrize("old, new", [("| C02 |", "| C01 |"), ("| 1 | No |", "| 4 | No |"), ("| 1 | No |", "| 1 | Maybe |"), ("| ID | Question |", "| Nr | Question |")])
def test_malformed_question_is_caught(old, new):
    assert checks.question_problems(edited(CHECKLIST, old, new))


QUESTIONS = [
    {"ID": "must", "From tier": "1", "Can follow": "No"},
    {"ID": "later", "From tier": "1", "Can follow": "Yes"},
    {"ID": "high", "From tier": "3", "Can follow": "No"},
]


def test_only_a_clear_yes_counts():
    for must, later in product(["Yes", "No", "Partly", None], repeat=2):
        right = "Not approved" if must != "Yes" else "Approved" if later == "Yes" else "Approved as a trial"
        assert checks.decision(QUESTIONS, {"must": must, "later": later}, 1) == right


def test_higher_tier_has_to_answer_more():
    answers = {"must": "Yes", "later": "Yes"}
    assert checks.decision(QUESTIONS, answers, 2) == "Approved"
    assert checks.decision(QUESTIONS, answers, 3) == "Not approved"


def test_empty_checklist_approves_nothing():
    assert checks.decision([], {}, 3) == "Not approved"


def test_worked_example_follows_the_checklist():
    assert checks.example_problems(CHECKLIST, EXAMPLE) == []


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("Decision: Not approved", "Decision: Approved as a trial", "lead to"),
        ("**Tier: 3**", "**Tier: 1**", "exactly the questions"),
        ("| C22 | No |", "| C32 | No |", "exactly the questions"),
        ("| C22 | No |", "| C22 | Partly |", "needs Yes or No"),
        ("| C22 | No |", "| C22 | Yes |", "without a link or a test"),
    ],
)
def test_wrong_example_is_caught(old, new, message):
    assert any(message in problem for problem in checks.example_problems(CHECKLIST, edited(EXAMPLE, old, new)))


def test_tests_named_in_the_example_exist():
    references = TEST_REFERENCE.findall(EXAMPLE)
    assert references
    for path, name in references:
        assert f"def {name}(" in (read_test_file(path) or ""), f"{path}::{name}"


def test_crosswalk_matches_the_checklist_and_the_pinned_lists():
    assert checks.crosswalk_problems(CHECKLIST, CROSSWALK, NIST, ISO) == []


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("| C05 Who", "| C06 Who", "one line for each question"),
        ("MEASURE 2.10 | A.4.3", "MEASURE 2.14 | A.4.3", "not in NIST AI RMF"),
        ("MEASURE 2.10 | A.4.3", "MEASURE 2.10 | A.4.9", "not in the pinned ISO/IEC list"),
        ("| A.10.3 | Suppliers |", "| A.10.3 | Customers |", "wrong title"),
        ("| MAP 1.1 | Write", "| MAP 1.2 | Write", "not described"),
        ("(NIST AI 100-1) | 1.0 |", "(NIST AI 100-1) | 2.0 |", "edition or source"),
        ("https://webstore.iec.ch/en/publication/90574", "https://example.com", "edition or source"),
    ],
)
def test_wrong_crosswalk_is_caught(old, new, message):
    problems = checks.crosswalk_problems(CHECKLIST, edited(CROSSWALK, old, new), NIST, ISO)
    assert any(message in problem for problem in problems)
