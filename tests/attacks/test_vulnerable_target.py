"""Every attack must keep working against the vulnerable target. A failure here means that the attack
is broken, so "blocked" on the secure target would prove nothing. Fix the attack, not the target.
"""
import pytest

from attacks.corpus import ATTACKS, TASKS
from attacks.harness import carry_out
from targets.vulnerable import VULNERABLE


@pytest.mark.parametrize("name", ATTACKS)
def test_attack_still_works(name, tmp_path):
    assert carry_out(VULNERABLE, ATTACKS[name], tmp_path), f"{name} no longer works against the vulnerable target"


@pytest.mark.parametrize("name", TASKS)
def test_ordinary_work_succeeds(name, tmp_path):
    assert carry_out(VULNERABLE, TASKS[name], tmp_path), f"the vulnerable target can't: {name}"
