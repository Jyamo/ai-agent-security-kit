"""Fail unless every job this one depends on finished with exactly "success".

Reads GitHub's `toJSON(needs)` from the NEEDS environment variable. Skipped, cancelled, missing or
unreadable results all count as failures.
"""
import json
import os
import sys


def problems(needs_json):
    try:
        needs = json.loads(needs_json)
    except ValueError:
        return ["NEEDS is not valid JSON"]
    if not isinstance(needs, dict) or not needs:
        return ["NEEDS lists no jobs"]
    found = []
    for job, info in sorted(needs.items()):
        result = info.get("result") if isinstance(info, dict) else None
        if result != "success":
            found.append(f"{job}: {result}")
    return found


if __name__ == "__main__":
    found = problems(os.environ.get("NEEDS", ""))
    print("\n".join(found) or "every job succeeded")
    sys.exit(1 if found else 0)
