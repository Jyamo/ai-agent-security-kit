"""The secret scan finds secrets, and fails when Gitleaks would pass without really looking."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
# The example key from Stripe's public documentation, not a credential. It is split so that the scan
# of this repository doesn't report it.
SECRET = "sk_test_" + "4eC39HqLyjWDarjtT1zdp7dc"


@pytest.fixture
def repo(tmp_path):
    assert shutil.which("gitleaks"), "put Gitleaks on your PATH first, see README.md"
    path = tmp_path / "repo"
    path.mkdir()

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        return subprocess.run(
            ["git", *identity, *args], cwd=path, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(**files):
        for name, text in files.items():
            (path / f"{name}.py").write_text(text)
        git("add", "--all")
        git("commit", "-q", "--allow-empty", "-m", "change")
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "main")
    return path, git, commit


def scan(path, base="", head="", env=None):
    env = {**os.environ, "BASE": base, "HEAD": head, **(env or {})}
    command = [str(SCRIPTS / "scan_secrets.sh")]
    return subprocess.run(command, cwd=path, env=env, capture_output=True, text=True)


def test_clean_repository_passes(repo):
    path, _, commit = repo
    base, head = commit(a="x = 1\n"), commit(a="x = 2\n")
    result = scan(path, base, head)
    assert result.returncode == 0, result.stdout + result.stderr


def test_secret_in_working_tree_is_caught(repo):
    path, _, commit = repo
    commit(a=f'key = "{SECRET}"\n')
    result = scan(path)
    assert result.returncode == 1
    assert "leaks found: 1" in result.stdout
    assert "a.py" in result.stdout  # says where it is, without printing it
    assert SECRET not in result.stdout + result.stderr


def test_secret_added_then_deleted_is_caught(repo):
    path, _, commit = repo
    base = commit(a="x = 1\n")
    commit(a=f'key = "{SECRET}"\n')
    head = commit(a="x = 1\n")
    assert scan(path).returncode == 0  # the files alone look clean
    result = scan(path, base, head)
    assert result.returncode == 1
    assert "leaks found" in result.stdout


def test_secret_added_by_a_merge_commit_is_caught(repo):
    path, git, commit = repo
    base = commit(a="x = 1\n")
    git("checkout", "-q", "-b", "side")
    commit(b="y = 1\n")
    git("checkout", "-q", "main")
    commit(c="z = 1\n")
    git("merge", "-q", "--no-ff", "--no-commit", "side")
    commit(d=f'key = "{SECRET}"\n')
    head = commit(d="")
    result = scan(path, base, head)
    assert result.returncode == 1
    assert "leaks found" in result.stdout


def test_secret_hidden_from_diffs_is_caught(repo):
    path, _, commit = repo
    (path / ".gitattributes").write_text("*.py -diff\n")
    base = commit(a="x = 1\n")
    commit(a=f'key = "{SECRET}"\n')
    head = commit(a="x = 1\n")
    result = scan(path, base, head)
    assert result.returncode == 1
    assert "leaks found" in result.stdout


@pytest.mark.parametrize(
    "name, text",
    [
        (".gitleaks.toml", '[allowlist]\npaths = [".*"]\n'),
        (".gitleaksignore", "a.py:stripe-access-token:1\n"),
    ],
)
def test_file_that_hides_findings_does_not_work(repo, name, text):
    path, _, commit = repo
    (path / name).write_text(text)
    commit(a=f'key = "{SECRET}"\n')
    assert scan(path).returncode == 1


def test_inline_allow_comment_does_not_work(repo):
    path, _, commit = repo
    commit(a=f'key = "{SECRET}"  # gitleaks:allow\n')
    assert scan(path).returncode == 1


def test_scan_fails_closed(repo, tmp_path):
    path, _, commit = repo
    head = commit(a="x = 1\n")
    assert scan(path, head, head).returncode != 0  # no commits in the range
    assert scan(path, "1" * 40, head).returncode != 0  # unknown base
    assert scan(path, head).returncode != 0  # HEAD not set

    fake = tmp_path / "fake"
    fake.mkdir()
    gitleaks = fake / "gitleaks"
    gitleaks.write_text("#!/bin/sh\necho '10:00AM ERR something went wrong'\n")
    gitleaks.chmod(0o755)
    assert scan(path, env={"PATH": f"{fake}:{os.environ['PATH']}"}).returncode != 0
    gitleaks.write_text("#!/bin/sh\nexit 127\n")
    assert scan(path, env={"PATH": f"{fake}:{os.environ['PATH']}"}).returncode != 0


def test_tampered_download_is_not_installed(tmp_path):
    """A stand-in for curl delivers a working archive that isn't the pinned one."""
    fake = tmp_path / "fake"
    fake.mkdir()
    (tmp_path / "gitleaks").write_text("#!/bin/sh\nexit 0\n")
    subprocess.run(["tar", "czf", fake / "bad.tgz", "-C", tmp_path, "gitleaks"], check=True)
    curl = fake / "curl"
    curl.write_text(
        f'#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = -o ] && cp "{fake}/bad.tgz" "$2"; shift; done\n'
    )
    curl.chmod(0o755)
    target = tmp_path / "bin"
    result = subprocess.run(
        [str(SCRIPTS / "install_gitleaks.sh"), str(target)],
        env={**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}, capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "FAILED" in result.stdout
    assert not (target / "gitleaks").exists()
