"""Take out each control in tests/removals.yaml, one at a time, and require its test to fail.

    python -m scripts.control_removal        every control, as in CI
    python -m scripts.control_removal A03    only the removals for one row of the threat model

Every removal happens in a throwaway copy of the repository. It only counts if the named test passes
with the control, and fails *on its assertion* without it: a crash proves nothing.
"""
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REMOVALS = ROOT / "tests/removals.yaml"
FIELDS = {"control", "removes", "file", "old", "new", "test"}
ASSERTION = ("AssertionError", "assert ", "Failed: DID NOT RAISE")


def load() -> list[dict]:
    removals = yaml.safe_load(REMOVALS.read_text())
    for removal in removals:
        if set(removal) != FIELDS:
            raise ValueError(f"a removal needs exactly these fields: {', '.join(sorted(FIELDS))}")
    return removals


def problem(removal: dict, root: Path = ROOT) -> str | None:
    """Return why this removal doesn't prove the control, or None if it does."""
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "copy"
        shutil.copytree(root, copy, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
        subprocess.run(["git", "init", "--quiet"], cwd=copy, check=True)  # some tests list the files
        before = _failures(copy, removal["test"])
        if before != []:
            return f"the test doesn't pass even with the control: {before}"

        file = copy / removal["file"]
        text = file.read_text()
        if text.count(removal["old"]) != 1:
            return "the edit no longer applies"
        file.write_text(text.replace(removal["old"], removal["new"]))
        after = _failures(copy, removal["test"])
    if after is None:
        return "the test could not run"
    if not after:
        return "the test still passes without the control"
    if not all(message.startswith(ASSERTION) for message in after):
        return f"the test crashed instead of failing on its assertion: {after}"
    return None


def _failures(root: Path, test: str) -> list[str] | None:
    """Run one test. Returns its failure messages, or None if it didn't run properly."""
    report = root.parent / "report.xml"
    report.unlink(missing_ok=True)
    subprocess.run(
        [sys.executable, "-m", "pytest", "--quiet", "-p", "no:cacheprovider", f"--junitxml={report}", test],
        cwd=root, capture_output=True, check=False,
    )
    if not report.exists():
        return None
    cases = list(ElementTree.parse(report).getroot().iter("testcase"))
    if not cases or any(case.find("error") is not None or case.find("skipped") is not None for case in cases):
        return None
    return [case.find("failure").get("message", "") for case in cases if case.find("failure") is not None]


def main(only: str | None = None) -> int:
    removals = [removal for removal in load() if only in (None, removal["control"])]
    if not removals:
        print("no removals to try")
        return 1
    with ThreadPoolExecutor(4) as pool:
        problems = list(pool.map(problem, removals))
    for removal, found in zip(removals, problems, strict=True):
        print(f"{'FAILED' if found else 'proven'}  {removal['control']}  without {removal['removes']}")
        if found:
            print(f"        {removal['test']}: {found}")
    return 1 if any(problems) else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
