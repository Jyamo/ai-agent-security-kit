"""The two scripts CI depends on fail closed."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import all_green, check_commits

ROOT = Path(__file__).resolve().parents[2]


def run_script(name, cwd=ROOT, **env):
    clean = {k: v for k, v in os.environ.items() if k not in {"NEEDS", "BASE", "HEAD"}}
    command = [sys.executable, str(ROOT / "scripts" / name)]
    return subprocess.run(command, cwd=cwd, env=clean | env, capture_output=True).returncode


def results(**jobs):
    return json.dumps({job: {"result": result, "outputs": {}} for job, result in jobs.items()})


def test_all_green_passes_only_when_every_job_succeeded():
    assert all_green.problems(results(a="success", b="success")) == []
    assert run_script("all_green.py", NEEDS=results(a="success")) == 0


@pytest.mark.parametrize(
    "needs",
    [
        results(a="success", b="skipped"),
        results(a="success", b="failure"),
        results(a="success", b="cancelled"),
        '{"a": {}}',
        '{"a": null}',
        "{}",
        "[]",
        "",
        "not json",
    ],
)
def test_all_green_fails_closed(needs):
    assert run_script("all_green.py", NEEDS=needs) == 1


@pytest.fixture
def repo(tmp_path):
    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        return subprocess.run(
            ["git", *identity, *args], cwd=tmp_path, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-q")

    def commit(message):
        git("commit", "-q", "--allow-empty", "-m", message)
        return git("rev-parse", "HEAD")

    return tmp_path, commit


def test_clean_commits_pass(repo):
    path, commit = repo
    base = commit("start")
    commit("one\n\nCo-Authored-By: Someone <s@example.com>")
    head = commit("two")
    assert len(check_commits.messages(base, head, cwd=path)) == 2
    assert run_script("check_commits.py", cwd=path, BASE=base, HEAD=head) == 0
    assert run_script("check_commits.py", cwd=path, HEAD=head) == 0


@pytest.mark.parametrize("line", ["Claude-Session: x", "see https://claude.ai/code/session_x"])
def test_session_trailer_is_caught_anywhere_in_the_range(repo, line):
    path, commit = repo
    base = commit("start")
    commit(f"one\n\n{line}")
    head = commit("two")
    assert run_script("check_commits.py", cwd=path, BASE=base, HEAD=head) == 1


def test_commit_check_fails_closed(repo):
    path, commit = repo
    head = commit("start")
    assert run_script("check_commits.py", cwd=path, BASE=head, HEAD=head) == 1  # empty range
    assert run_script("check_commits.py", cwd=path, BASE="0" * 40, HEAD=head) == 1  # unknown base
    assert run_script("check_commits.py", cwd=path) == 1  # HEAD not set
