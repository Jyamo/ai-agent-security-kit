"""Checks on the intake checklist and its worked example. Each returns a list of problems.

A missing or unclear answer counts as No, here and in the checklist itself.
"""
import re

from tests.repo.checks import TEST_REFERENCE

DECISION = re.compile(r"^\*\*Decision: (.+)\*\*$", re.MULTILINE)
TIER = re.compile(r"^\*\*Tier: ([123])\*\*$", re.MULTILINE)
QUESTION_FIELDS = ["ID", "Question", "Evidence", "From tier", "Can follow"]


def rows(text, *header):
    """The rows of every table with exactly this header."""
    found, current = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            current = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if current is None:
            current = cells
        elif current == list(header) and not set("".join(cells)) <= set("-: "):
            found.append(dict(zip(header, cells, strict=True)))
    return found


def question_problems(checklist):
    questions = rows(checklist, *QUESTION_FIELDS)
    found = [] if questions else ["no questions found"]
    if [question["ID"] for question in questions] != [f"C{number:02}" for number in range(1, len(questions) + 1)]:
        found.append("questions must be numbered without gaps or repeats")
    for question in questions:
        if question["From tier"] not in {"1", "2", "3"} or question["Can follow"] not in {"Yes", "No"}:
            found.append(f"{question['ID']}: unclear tier or whether it can follow")
        if not question["Question"].endswith("?") or not question["Evidence"]:
            found.append(f"{question['ID']}: needs a question and the evidence for it")
    return found


def decision(questions, answers, tier):
    """The decision that the rules in step 3 lead to."""
    required = [question for question in questions if int(question["From tier"]) <= tier]
    no = [question for question in required if answers.get(question["ID"]) != "Yes"]
    if not required or any(question["Can follow"] != "Yes" for question in no):
        return "Not approved"
    return "Approved as a trial" if no else "Approved"


def example_problems(checklist, example):
    questions = rows(checklist, *QUESTION_FIELDS)
    given = rows(example, "ID", "Answer", "Evidence, or what is missing")
    stated, tier = DECISION.findall(example), TIER.findall(example)
    if len(stated) != 1 or len(tier) != 1:
        return ["the example needs one decision and one tier"]
    found = []
    required = [question["ID"] for question in questions if question["From tier"] <= tier[0]]
    if [answer["ID"] for answer in given] != required:
        found.append("the example must answer exactly the questions for its tier, in order")
    for answer in given:
        evidence = answer["Evidence, or what is missing"]
        if answer["Answer"] not in {"Yes", "No"} or not evidence:
            found.append(f"{answer['ID']}: needs Yes or No, and a reason")
        if answer["Answer"] == "Yes" and "](" not in evidence and not TEST_REFERENCE.search(evidence):
            found.append(f"{answer['ID']}: Yes without a link or a test as evidence")
    right = decision(questions, {answer["ID"]: answer["Answer"] for answer in given}, int(tier[0]))
    if stated[0] != right:
        found.append(f"the answers lead to {right!r}, not {stated[0]!r}")
    return found


NO_TITLE = "No title fits"
STEPS = ["Step 1", "Step 3", "Step 4"]


def crosswalk_problems(checklist, crosswalk, nist, iso):
    """`nist` and `iso` are the pinned lists from mappings/."""
    lines = rows(crosswalk, "Question", "NIST AI RMF 1.0", "ISO/IEC 42001:2023")
    nist_words = rows(crosswalk, "ID", "In our words")
    iso_words = rows(crosswalk, "Number", "Short title", "In our words, based on the title")
    expected = [question["ID"] for question in rows(checklist, *QUESTION_FIELDS)] + STEPS
    found = []
    if [re.match(r"C\d\d|Step \d|", line["Question"])[0] for line in lines] != expected:
        found.append("the crosswalk must have one line for each question and step, in order")

    cited = [entry for line in lines for entry in line["NIST AI RMF 1.0"].split(", ")]
    numbers = [line["ISO/IEC 42001:2023"] for line in lines if line["ISO/IEC 42001:2023"] != NO_TITLE]
    numbers = [number for cell in numbers for number in cell.split(", ")]
    found += [f"not in NIST AI RMF {nist['edition']}: {entry}" for entry in sorted(set(cited) - set(nist["entries"]))]
    found += [f"not in the pinned ISO/IEC list: {number}" for number in sorted(set(numbers) - set(iso["entries"]))]
    for used, described in ((cited, [row["ID"] for row in nist_words]), (numbers, [row["Number"] for row in iso_words])):
        found += [f"used but not described, or the reverse: {name}" for name in sorted(set(used) ^ set(described))]
    found += [f"{row['Number']}: wrong title" for row in iso_words if iso["entries"].get(row["Number"]) != row["Short title"]]
    for pinned in (nist, iso):
        if not any(pinned["page"] in line and f"| {pinned['edition']} |" in line for line in crosswalk.splitlines()):
            found.append(f"the edition or source is missing: {pinned['title']}")
    return found
