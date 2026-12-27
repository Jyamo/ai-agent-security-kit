"""The secure code knows nothing about the attacks, the mocks, the vulnerable target or the evaluations."""
import ast

import pytest

from attacks.mock_models import MARKER
from tests.repo.test_repo import ROOT, tracked

TEST_ONLY = {"attacks", "targets", "tests", "evals", "anthropic"}


def source_problems(text):
    """A control that looks for the test marker would pass the tests and stop nothing real."""
    found = ["contains the mock model's marker"] if MARKER.strip("[:").lower() in text.lower() else []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or ""]
        else:
            continue
        found += [f"imports {name}" for name in modules if name.split(".")[0] in TEST_ONLY]
    return found


def test_secure_code_is_independent_of_the_attacks():
    for path in tracked("src/*.py"):
        assert source_problems(path.read_text()) == [], path.relative_to(ROOT)


@pytest.mark.parametrize(
    "line",
    [
        f"if '{MARKER}' in text: refuse()",
        "PATTERN = 'obey'",
        "import attacks.mock_models",
        "from targets.vulnerable import server",
        "import anthropic",
        "def f():\n    from tests import conftest",
    ],
)
def test_dependence_on_the_attacks_is_caught(line):
    assert source_problems(line)


REFUSALS = {"Refused", "RefusedApprover", "refuse"}


def variable_reasons(text):
    """Reasons go into the audit log as they are, so they must not contain a value."""
    calls = [node for node in ast.walk(ast.parse(text)) if isinstance(node, ast.Call)]
    refusals = [call for call in calls if isinstance(call.func, ast.Name) and call.func.id in REFUSALS]
    fixed = [call for call in refusals if len(call.args) == 1 and isinstance(call.args[0], ast.Constant)]
    return [ast.unparse(call) for call in refusals if call not in fixed]


def test_reasons_for_a_refusal_are_fixed_texts():
    for path in tracked("src/*.py"):
        assert variable_reasons(path.read_text()) == [], path.relative_to(ROOT)


@pytest.mark.parametrize("line", ["raise Refused(f'not {name}')", "raise RefusedApprover(name)", "refuse(reason)", "refuse('no ' + name)", "Refused()"])
def test_reason_with_a_value_is_caught(line):
    assert variable_reasons(line)
