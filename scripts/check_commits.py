"""Fail if a commit message carries an assistant session trailer or session link.

Checks BASE..HEAD when BASE is set, otherwise HEAD alone. An empty range or a git error fails.
"""
import os
import re
import subprocess
import sys

SESSION = re.compile(r"^claude-session:|claude\.ai/code/session", re.IGNORECASE | re.MULTILINE)


def messages(base, head, cwd=None):
    """Return {commit: message} for the range. Raises if git fails."""
    selection = [f"{base}..{head}"] if base else ["-1", head]
    out = subprocess.run(
        ["git", "log", "-z", "--format=%H%n%B", *selection, "--"],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout
    return dict(entry.split("\n", 1) for entry in out.split("\0") if entry.strip())


def problems(commits):
    if not commits:
        return ["no commits found to check"]
    return [f"{sha[:12]}: session trailer or link" for sha, text in commits.items() if SESSION.search(text)]


if __name__ == "__main__":
    head = os.environ.get("HEAD")
    if not head:
        sys.exit("HEAD is not set")
    commits = messages(os.environ.get("BASE"), head)
    found = problems(commits)
    print("\n".join(found) or f"checked {len(commits)} commit(s)")
    sys.exit(1 if found else 0)
