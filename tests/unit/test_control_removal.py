"""The control-removal job can't be satisfied by a removal that proves nothing."""
import pytest

from scripts import control_removal

CODE = "def allowed(user):\n    return user == 'alice'\n"
TESTS = """
import control

def test_notices():
    assert not control.allowed("bob")

def test_does_not_notice():
    assert control.allowed("alice")

def test_crashes():
    assert control.allowed("bob") + 1 == 1

def test_already_fails():
    assert False
"""
REMOVE = {"file": "control.py", "old": "user == 'alice'", "new": "True"}


@pytest.fixture
def repository(tmp_path):
    (tmp_path / "control.py").write_text(CODE)
    (tmp_path / "test_it.py").write_text(TESTS)
    (tmp_path / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
    return tmp_path


def test_removal_that_is_noticed_counts(repository):
    assert control_removal.problem(REMOVE | {"test": "test_it.py::test_notices"}, repository) is None


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"test": "test_it.py::test_does_not_notice"}, "still passes"),
        ({"test": "test_it.py::test_crashes", "new": "None"}, "crashed"),
        ({"test": "test_it.py::test_already_fails"}, "doesn't pass even with the control"),
        ({"test": "test_it.py::test_that_does_not_exist"}, "doesn't pass even with the control"),
        ({"test": "test_it.py::test_notices", "new": "("}, "could not run"),
        ({"test": "test_it.py::test_notices", "old": "gone"}, "no longer applies"),
        ({"test": "test_it.py::test_notices", "old": "user"}, "no longer applies"),  # not unique
    ],
)
def test_removal_that_proves_nothing_is_caught(repository, changes, message):
    assert message in control_removal.problem(REMOVE | changes, repository)


@pytest.mark.parametrize("problems, code", [([None, None], 0), ([None, "still passes"], 1), ([], 1)])
def test_job_fails_unless_every_removal_is_proven(monkeypatch, problems, code):
    removal = {"control": "A00", "removes": "x", "test": "t"}
    monkeypatch.setattr(control_removal, "load", lambda: [removal | {"found": found} for found in problems])
    monkeypatch.setattr(control_removal, "problem", lambda removal: removal["found"])
    assert control_removal.main() == code


@pytest.mark.parametrize("only, code", [("A01", 0), ("A02", 1), ("A99", 1)])
def test_one_control_can_be_tried_alone(monkeypatch, only, code):
    removals = [{"control": "A01", "removes": "x", "test": "t"}, {"control": "A02", "removes": "x", "test": "t"}]
    monkeypatch.setattr(control_removal, "load", lambda: removals)
    monkeypatch.setattr(control_removal, "problem", lambda removal: "still passes" if removal["control"] == "A02" else None)
    assert control_removal.main(only) == code
