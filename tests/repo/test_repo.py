"""The repository follows its own rules, and the check notices when a protection is removed.

Each "removed" case edits a copy of the real file. If the edit no longer applies, the test fails,
so a case can't go stale unnoticed.
"""
import subprocess
from pathlib import Path

import pytest

from scripts import check_environment, control_removal, frameworks
from tests.repo import checks

ROOT = Path(__file__).resolve().parents[2]
CI = (ROOT / ".github/workflows/ci.yml").read_text()
EVALS = (ROOT / ".github/workflows/real-model-evals.yml").read_text()
SCORECARD = (ROOT / ".github/workflows/scorecard.yml").read_text()
DEPENDABOT = (ROOT / ".github/dependabot.yml").read_text()
THREAT_MODEL = (ROOT / "docs/threat-model.md").read_text()
KNOWN_IDS = {key for pinned in frameworks.load()[1].values() for key in pinned["entries"]}
CHECKOUT = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"


def tracked(*patterns):
    """Tracked plus new, not ignored, files. Never empty: a check with no input proves nothing."""
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", *patterns],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    files = [ROOT / line for line in out.splitlines() if (ROOT / line).exists()]
    assert files, f"no files match {patterns}"
    return files


def edited(text, old, new):
    assert old in text, f"the edit no longer applies: {old!r}"
    return text.replace(old, new, 1)


def read_test_file(path):
    file = ROOT / path
    return file.read_text() if file.is_file() else None


# --- Workflows ---


def test_workflows_follow_the_rules():
    for path in tracked(".github/workflows/*"):
        assert checks.workflow_problems(path.read_text()) == [], path.name


def assert_caught(old, new, message):
    assert any(message in problem for problem in checks.workflow_problems(edited(CI, old, new)))


@pytest.mark.parametrize(
    "old, new, message",
    [
        (CHECKOUT, "actions/checkout@v7", "not pinned"),
        (CHECKOUT, "actions/checkout@3d3c42e # v7.0.1", "not pinned"),
        (CHECKOUT, "docker://alpine:3", "not pinned"),
        (CHECKOUT, "./somewhere-else", "not pinned"),
        (" # v7.0.1", "", "missing version comment"),
    ],
)
def test_unpinned_action_is_caught(old, new, message):
    assert_caught(old, new, message)


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("permissions:\n  contents: read\n", "", "top-level permissions"),
        ("permissions:\n  contents: read\n", "permissions: write-all\n", "top-level permissions"),
        ("  contents: read\n", "  contents: write\n", "top-level permissions"),
        ("  repo-checks:\n", "  repo-checks:\n    permissions: {contents: write}\n", "job permissions"),
        ("  repo-checks:\n", "  repo-checks:\n    permissions: write-all\n", "job permissions"),
        ("persist-credentials: false", "persist-credentials: true", "persist-credentials"),
        ("persist-credentials: false", "clean: true", "persist-credentials"),
    ],
)
def test_excess_token_access_is_caught(old, new, message):
    assert_caught(old, new, message)


@pytest.mark.parametrize(
    "old, new",
    [
        ("      contents: read\n      actions", "      contents: write\n      actions"),
        ("    if: ${{ !github.event.repository.private }}\n", ""),
        ("  workflow_dispatch:\n", "  workflow_dispatch:\n  pull_request:\n"),
        ("    steps:\n", "    steps:\n      - run: echo hello\n"),
        ("actions/upload-artifact@", "someone/else@"),
        ("ossf/scorecard-action@", "actions/checkout@"),
    ],
)
def test_only_the_scorecard_job_may_write(old, new):
    problems = checks.workflow_problems(edited(SCORECARD, old, new))
    assert any("job permissions" in problem for problem in problems)


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("  pull_request:\n", "  pull_request_target:\n", "forbidden trigger"),
        ("  workflow_dispatch:\n", "  workflow_run: {workflows: [x]}\n", "forbidden trigger"),
        ("${{ toJSON(needs) }}", "${{ secrets.MODEL_API_KEY }}", "may use secrets"),
        ("run: uv run --locked pytest", "run: echo ${{ github.head_ref }}", "through `env`"),
    ],
)
def test_untrusted_pull_request_exposure_is_caught(old, new, message):
    assert_caught(old, new, message)


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("  workflow_dispatch:\n", "  pull_request:\n  workflow_dispatch:\n", "may use secrets"),
        ("  workflow_dispatch:\n", "  schedule: [{cron: '0 0 * * *'}]\n  workflow_dispatch:\n", "may use secrets"),
        ("    environment: real-model-evals\n", "", "name its environment"),
        ("    environment: real-model-evals\n", "    environment: ${{ inputs.model }}\n", "name its environment"),
        ("    needs: check-environment\n", "", "wait for check-environment"),
        ("    needs: check-environment\n", "    needs: check-environment\n    if: always()\n", "wait for check-environment"),
        ("permissions:\n", "env: {KEY: '${{ secrets.ANTHROPIC_API_KEY }}'}\npermissions:\n", "whole workflow"),
        ("    timeout-minutes: 60\n", "    env: {KEY: '${{ secrets.ANTHROPIC_API_KEY }}'}\n", "single step"),
        ("- run: uv sync --locked", "- env: {KEY: '${{ secrets.OTHER }}'}\n        run: uv sync --locked", "single step"),
        ('--model "$MODEL"', '--model "${{ inputs.model }}"', "through `env`"),
    ],
)
def test_exposed_model_key_is_caught(old, new, message):
    assert any(message in problem for problem in checks.workflow_problems(edited(EVALS, old, new)))


def test_environment_of_the_model_key_is_checked():
    assert checks.environment_check_problems(EVALS) == []


@pytest.mark.parametrize(
    "old, new",
    [
        ("ENVIRONMENT: real-model-evals", "ENVIRONMENT: another"),
        ("run: python3 scripts/check_environment.py", "run: python3 scripts/check_environment.py || true"),
        ("  check-environment:\n", "  check-environment:\n    if: false\n"),
        ("    environment: real-model-evals\n", "    environment: production\n"),
    ],
)
def test_unchecked_environment_is_caught(old, new):
    assert checks.environment_check_problems(edited(EVALS, old, new))


SELECTED = {"deployment_branch_policy": {"protected_branches": False, "custom_branch_policies": True}}
MAIN = {"name": "main", "type": "branch"}


def test_environment_limited_to_main_is_accepted():
    assert check_environment.problems(SELECTED, {"branch_policies": [MAIN]}) == []


@pytest.mark.parametrize(
    "environment, rules",
    [
        ({"deployment_branch_policy": None}, [MAIN]),  # what a new environment looks like
        ({}, [MAIN]),
        ({"deployment_branch_policy": {"protected_branches": True, "custom_branch_policies": False}}, [MAIN]),
        (SELECTED, []),
        (SELECTED, [{"name": "*", "type": "branch"}]),
        (SELECTED, [MAIN, {"name": "claude/*", "type": "branch"}]),
        (SELECTED, [{"name": "main", "type": "tag"}]),
    ],
)
def test_open_environment_is_refused(environment, rules):
    assert check_environment.problems(environment, {"branch_policies": rules})


def test_hidden_failure_is_caught():
    assert_caught("    timeout-minutes: 10\n", "    continue-on-error: true\n", "hides failures")


def test_all_green_covers_every_job():
    assert checks.aggregate_problems(CI) == []


@pytest.mark.parametrize(
    "old, new",
    [
        ("needs: [repo-checks, vulnerable-still-breaks, ", "needs: [repo-checks, "),
        ("secure-blocks-attacks, control-removal, commit", "secure-blocks-attacks, commit"),
        ("    if: ${{ always() }}\n", ""),
        ("  all-green:\n", "  mostly-green:\n"),
        ("run: python3 scripts/all_green.py", "run: python3 scripts/all_green.py || true"),
        ("NEEDS: ${{ toJSON(needs) }}", "NEEDS: '{}'"),
    ],
)
def test_weakened_all_green_is_caught(old, new):
    assert checks.aggregate_problems(edited(CI, old, new))


ATTACK_TESTS = [str(path.relative_to(ROOT)) for path in tracked("tests/attacks/test_*.py")]


def test_ci_runs_every_test():
    assert checks.test_job_problems(CI, ATTACK_TESTS) == []


@pytest.mark.parametrize(
    "old, new",
    [
        ("pytest tests/attacks/test_vulnerable_target.py", "pytest tests/attacks/test_vulnerable_target.py || true"),
        ("pytest tests/attacks/test_vulnerable_target.py", "pytest tests/attacks/test_vulnerable_target.py -k A01"),
        ("  vulnerable-still-breaks:\n", "  vulnerable-still-breaks:\n    if: false\n"),
        ("--ignore=tests/attacks", "--ignore=tests"),
        ("python -m scripts.control_removal", "python -m scripts.control_removal || true"),
    ],
)
def test_test_that_ci_does_not_run_is_caught(old, new):
    assert checks.test_job_problems(edited(CI, old, new), ATTACK_TESTS)


def test_ci_scans_for_secrets():
    assert checks.secret_scan_problems(CI) == []


@pytest.mark.parametrize(
    "old, new",
    [
        ("  secret-scan:\n", "  other-scan:\n"),
        ("  secret-scan:\n", "  secret-scan:\n    if: false\n"),
        ("- run: scripts/scan_secrets.sh", "- run: scripts/scan_secrets.sh || true"),
        ("- run: scripts/scan_secrets.sh\n        env:\n          BASE:", "- run: scripts/scan_secrets.sh\n        env:\n          OLD:"),
    ],
)
def test_weakened_secret_scan_is_caught(old, new):
    assert checks.secret_scan_problems(edited(CI, old, new))


# --- Dependabot ---


def test_dependabot_waits_a_week():
    assert checks.dependabot_problems(DEPENDABOT) == []


@pytest.mark.parametrize(
    "old, new",
    [
        ("    cooldown:\n      default-days: 7\n", ""),
        ("default-days: 7", "default-days: 6"),
        ("default-days: 7", "default-days: 7\n      semver-patch-days: 0"),
        ("default-days: 7", 'default-days: 7\n      exclude: ["*"]'),
        ("package-ecosystem: uv", "package-ecosystem: npm"),
    ],
)
def test_shortened_cooldown_is_caught(old, new):
    assert checks.dependabot_problems(edited(DEPENDABOT, old, new))


# --- Documents ---


def test_documents_follow_the_rules():
    for path in tracked("*.md"):
        problems = checks.document_problems(
            path.read_text(), lambda target: (path.parent / target).exists(), KNOWN_IDS
        )
        assert problems == [], path.relative_to(ROOT)


@pytest.mark.parametrize(
    "text",
    [
        "see PR 5",
        "fixed in #12",
        "https://github.com/o/r/pull/3",
        "[gone](missing.md)",
        "AML.T0051 is not linked",
        "[AML.T0051](https://atlas.mitre.org/techniques/AML.T0053)",
        "[AML.T0057](https://atlas.mitre.org/techniques/AML.T0057)",  # removed from ATLAS in 2026
        "LLM11:2026",
        "LLM01:2025",
        "ASI11",
    ],
)
def test_bad_document_is_caught(text):
    assert checks.document_problems(text, lambda target: False, KNOWN_IDS)


@pytest.mark.parametrize(
    "text",
    [
        "[AML.T0051.001 Indirect](https://atlas.mitre.org/techniques/AML.T0051.001)",
        "[section](#heading) and [web](https://example.com/#1)",
    ],
)
def test_good_document_is_accepted(text):
    assert checks.document_problems(text, lambda target: False, KNOWN_IDS) == []


# --- Threat model ---


def test_threat_model_claims_are_backed():
    assert checks.threat_model_problems(THREAT_MODEL, read_test_file) == []


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("| Implemented, not yet exercised |", "| Mostly done |", "unknown status"),
        ("| Implemented, not yet exercised | None", "| Implemented and tested | None", "names no test"),
        ("::test_unpinned_action_is_caught", "::test_that_does_not_exist", "no such test"),
        ("tests/repo/test_repo.py::", "tests/repo/missing.py::", "no such test"),
        ("| A02 |", "| A01 |", "duplicate ID"),
    ],
)
def test_unbacked_claim_is_caught(old, new, message):
    problems = checks.threat_model_problems(edited(THREAT_MODEL, old, new), read_test_file)
    assert any(message in problem for problem in problems)


def test_every_tested_control_has_a_removal():
    assert checks.removal_problems(THREAT_MODEL, control_removal.load()) == []


def test_tested_control_without_a_removal_is_caught():
    removals = control_removal.load()
    without_a07 = [removal for removal in removals if removal["control"] != "A07"]
    assert checks.removal_problems(THREAT_MODEL, without_a07) == ["A07: tested, but no removal proves it"]
    untested = edited(THREAT_MODEL, "| A03 |", "| A99 | threat | control | Documented only | None yet | risk |\n| A03 |")
    problems = checks.removal_problems(untested, [*removals, {"control": "A99", "test": "tests/x.py::test_x"}])
    assert problems == ["A99: has a removal, but doesn't claim to be tested", "A99: the row doesn't name tests/x.py::test_x"]


def test_empty_threat_model_is_caught():
    assert checks.threat_model_problems("# Threat model\n", read_test_file)
