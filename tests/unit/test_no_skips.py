"""A skipped test must fail the run, or a claim could rest on a test that never ran."""
from pathlib import Path

import pytest

CONFTEST = (Path(__file__).resolve().parents[1] / "conftest.py").read_text()


@pytest.mark.parametrize(
    "source, expected",
    [
        ("def test_a(): pass", 0),
        ("import pytest\ndef test_a(): pytest.skip()", 1),
        ("import pytest\n@pytest.mark.skip\ndef test_a(): pass", 1),
        ("import pytest\n@pytest.mark.xfail\ndef test_a(): assert False", 1),
        ("import pytest\npytest.skip(allow_module_level=True)", 1),
    ],
)
def test_skipped_tests_fail_the_run(pytester, source, expected):
    pytester.makeconftest(CONFTEST)
    # A second, passing test, so the run isn't failing merely because nothing ran.
    pytester.makepyfile(test_other="def test_ok(): pass", test_case=source)
    assert pytester.runpytest_subprocess().ret == expected
