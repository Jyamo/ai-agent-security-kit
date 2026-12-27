"""Fail unless the GitHub environment that holds the model API key can only be used from `main`.

Otherwise a changed workflow on any branch could read the key. Needs GH_TOKEN, REPOSITORY and
ENVIRONMENT. Any error, a missing environment and any other setting all fail.
"""
import json
import os
import sys
import urllib.error
import urllib.request


def problems(environment, policies):
    """`environment` and `policies` are GitHub's answers about the environment and its branch rules."""
    limits = environment.get("deployment_branch_policy") or {}
    if limits.get("custom_branch_policies") is not True:
        return ["the environment isn't limited to selected branches"]
    allowed = [(rule.get("name"), rule.get("type")) for rule in policies.get("branch_policies") or []]
    if allowed != [("main", "branch")]:
        return [f"only the branch main may use the environment, but the rules are: {allowed}"]
    return []


def _get(path):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['REPOSITORY']}/environments/{os.environ['ENVIRONMENT']}{path}",
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


if __name__ == "__main__":
    try:
        found = problems(_get(""), _get("/deployment-branch-policies"))
    except urllib.error.HTTPError as error:
        found = [f"GitHub answered {error.code}: no such environment, or this plan doesn't offer them here"]
    print("\n".join(found) or "the environment can only be used from main")
    sys.exit(1 if found else 0)
