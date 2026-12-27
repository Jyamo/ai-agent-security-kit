"""Checks on the repository itself. Each function takes text and returns a list of problems.

They work on text, not paths, so the tests can also feed them a copy of the real file with one
protection removed and confirm that the check notices.
"""
import ast
import json
import re

import yaml

# --- Workflows -----------------------------------------------------------------------------------

FORBIDDEN_TRIGGERS = {"pull_request_target", "workflow_run"}
PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
PUBLIC_ONLY = "${{ !github.event.repository.private }}"
SCORECARD_WRITES = {"security-events", "id-token"}
SCORECARD_ACTIONS = {  # what Scorecard accepts in a job that publishes results
    "actions/checkout", "ossf/scorecard-action", "actions/upload-artifact", "github/codeql-action/upload-sarif",
}
LOCAL_WORKFLOW = re.compile(r"^\./\.github/workflows/[\w.-]+\.ya?ml$")


def _load(text):
    doc = yaml.safe_load(text)
    if not isinstance(doc, dict) or not isinstance(doc.get("jobs"), dict) or not doc["jobs"]:
        raise ValueError("not a workflow with jobs")
    return doc


def _triggers(doc):
    on = doc.get("on", doc.get(True))  # YAML 1.1 reads a bare `on` key as the boolean true
    return {on} if isinstance(on, str) else set(on or ())


def workflow_problems(text):
    doc = _load(text)
    found = []
    triggers = _triggers(doc)
    if not triggers:
        found.append("no triggers found")
    for name in sorted(triggers & FORBIDDEN_TRIGGERS):
        found.append(f"forbidden trigger: {name}")
    if doc.get("permissions") not in ({}, {"contents": "read"}):
        found.append("top-level permissions must be exactly `contents: read` or empty")
    if re.search(r"\bsecrets\b", json.dumps(doc, default=str)) and triggers != {"workflow_dispatch"}:
        found.append("only a manual-only workflow may use secrets")
    if re.search(r"\bsecrets\b", json.dumps([doc.get("env"), doc.get("defaults")], default=str)):
        found.append("secrets must not be given to a whole workflow")
    if '"continue-on-error"' in json.dumps(doc, default=str):
        found.append("continue-on-error hides failures")

    for job_name, job in doc["jobs"].items():
        permissions = job.get("permissions", {})
        read_only = isinstance(permissions, dict) and not set(permissions.values()) - {"read", "none"}
        if not read_only and not _is_scorecard(job, triggers):
            found.append(f"{job_name}: job permissions must be a list of read-only scopes")
        steps = job.get("steps", [])
        if re.search(r"\bsecrets\b", json.dumps(job, default=str)):
            found.extend(f"{job_name}: {problem}" for problem in _secret_job_problems(job))
        for uses in [job.get("uses"), *(step.get("uses") for step in steps)]:
            if uses:
                found.extend(f"{job_name}: {problem}" for problem in _uses_problems(uses, text))
        for step in steps:
            if str(step.get("uses", "")).startswith("actions/checkout@"):
                if (step.get("with") or {}).get("persist-credentials") is not False:
                    found.append(f"{job_name}: checkout must set persist-credentials: false")
            if "${{" in str(step.get("run", "")):
                found.append(f"{job_name}: pass expressions to `run` through `env`, not inline")
    return found


def _is_scorecard(job, triggers):
    """The one job that may write: it runs only known actions, never for a pull request or in private."""
    permissions = job.get("permissions")
    if not isinstance(permissions, dict) or set(permissions.values()) - {"read", "write", "none"}:
        return False
    writes = {scope for scope, access in permissions.items() if access == "write"}
    actions = {str(step.get("uses", "")).split("@")[0] for step in job.get("steps", [])}
    return (
        writes <= SCORECARD_WRITES
        and "ossf/scorecard-action" in actions
        and actions <= SCORECARD_ACTIONS
        and not any("run" in step for step in job["steps"])
        and "pull_request" not in triggers
        and job.get("if") == PUBLIC_ONLY
    )


def _secret_job_problems(job):
    """A job with a secret takes it from an environment whose protection was checked first, and gives it
    to one step only."""
    found = []
    environment = job.get("environment")
    if not isinstance(environment, str) or "${{" in environment:
        found.append("a job that uses secrets must name its environment")
    if job.get("needs") != "check-environment" or "if" in job:
        found.append("a job that uses secrets must wait for check-environment to succeed")
    with_secret = [step for step in job.get("steps", []) if "secrets" in json.dumps(step, default=str)]
    outside = {key: value for key, value in job.items() if key != "steps"}
    in_env = [step for step in with_secret if "secrets" in json.dumps(step.get("env"), default=str) and "run" in step]
    if len(with_secret) != 1 or in_env != with_secret or "secrets" in json.dumps(outside, default=str):
        found.append("a secret must go to a single step, through its `env`")
    return found


def environment_check_problems(text):
    """`check-environment` must run the script on the same environment that the secret comes from."""
    jobs = _load(text)["jobs"]
    check = jobs.get("check-environment", {})
    names = {job["environment"] for job in jobs.values() if "environment" in job}
    runs = [
        step.get("env", {}).get("ENVIRONMENT")
        for step in check.get("steps", [])
        if step.get("run") == "python3 scripts/check_environment.py" and "if" not in step
    ]
    return [] if len(names) == 1 and runs == list(names) and "if" not in check else ["the environment isn't checked"]


def _uses_problems(uses, text):
    if LOCAL_WORKFLOW.match(uses):
        return []
    if not PINNED.match(uses):
        return [f"not pinned to a commit SHA: {uses}"]
    lines = [line for line in text.splitlines() if uses in line]
    if not all(re.search(r"@[0-9a-f]{40} # v\d+(\.\d+)*$", line.rstrip()) for line in lines):
        return [f"missing version comment: {uses}"]
    return []


def aggregate_problems(text):
    """`all-green` must run always, depend on every other job, and use the fail-closed script."""
    jobs = _load(text)["jobs"]
    gate = jobs.get("all-green")
    if not gate:
        return ["no all-green job"]
    found = []
    missing = set(jobs) - {"all-green"} - set(gate.get("needs") or ())
    if missing:
        found.append(f"all-green does not wait for: {', '.join(sorted(missing))}")
    if gate.get("if") != "${{ always() }}":
        found.append("all-green must run even when a job fails")
    if not any(
        step.get("run") == "python3 scripts/all_green.py"
        and step.get("env") == {"NEEDS": "${{ toJSON(needs) }}"}
        and "if" not in step
        for step in gate.get("steps", [])
    ):
        found.append("all-green must run scripts/all_green.py on the results")
    return found


def test_job_problems(text, attack_test_files):
    """Every test must run in CI: the attack tests in their own jobs, the rest in repo-checks."""
    jobs = _load(text)["jobs"]
    commands = {
        step.get("run")
        for job in jobs.values()
        for step in job.get("steps", [])
        if "if" not in job and "if" not in step
    }
    expected = ["uv run --locked pytest --ignore=tests/attacks"]
    expected += ["uv run --locked python -m scripts.control_removal"]
    expected += [f"uv run --locked pytest {path}" for path in attack_test_files]
    return [f"no job always runs: {command}" for command in expected if command not in commands]


def secret_scan_problems(text):
    """CI must run the scan on the files and, for a pull request, on every commit it adds."""
    job = _load(text)["jobs"].get("secret-scan")
    if not job:
        return ["no secret-scan job"]
    found = []
    steps = job.get("steps", [])
    if "if" in job or any("if" in step for step in steps):
        found.append("secret-scan must not be conditional")
    if not any((step.get("with") or {}).get("fetch-depth") == 0 for step in steps):
        found.append("secret-scan needs the full history")
    env = {
        "BASE": "${{ github.event.pull_request.base.sha }}",
        "HEAD": "${{ github.event.pull_request.head.sha || github.sha }}",
    }
    if not any(step.get("run") == "scripts/scan_secrets.sh" and step.get("env") == env for step in steps):
        found.append("secret-scan must run scripts/scan_secrets.sh on the pull request's commits")
    return found


# --- Dependabot ----------------------------------------------------------------------------------


def dependabot_problems(text, ecosystems=("github-actions", "uv"), minimum_days=7):
    updates = (yaml.safe_load(text) or {}).get("updates") or []
    found = [
        f"{name} is not covered"
        for name in ecosystems
        if name not in {entry.get("package-ecosystem") for entry in updates}
    ]
    for entry in updates:
        cooldown = entry.get("cooldown") or {}
        days = [value for key, value in cooldown.items() if key.endswith("-days")]
        if "default-days" not in cooldown or min(days) < minimum_days:
            found.append(f"{entry.get('package-ecosystem')}: cooldown is under {minimum_days} days")
        if "exclude" in cooldown:
            found.append(f"{entry.get('package-ecosystem')}: cooldown has exclusions")
    return found


# --- Documents -----------------------------------------------------------------------------------

PR_REFERENCE = re.compile(r"/pull/\d+|\bPRs?\s*#?\d+|\bpull request\s*#?\d+|(?<![\w&/#])#\d+\b", re.IGNORECASE)
MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
ATLAS_LINKED = re.compile(r"\[`?(AML\.T\d{4}(?:\.\d{3})?)[^\]]*\]\(https://atlas\.mitre\.org/techniques/\1\)")
ATLAS_ID = re.compile(r"AML\.T\d{4}(?:\.\d{3})?")
FRAMEWORK_ID = re.compile(r"AML\.T\d{4}(?:\.\d{3})?|\bLLM\d\d:\d{4}|\bASI\d\d\b")


def document_problems(text, exists, known_ids):
    """`exists(target)` says whether a relative link target exists. `known_ids` are framework IDs."""
    found = [f"links to a pull request: {m.group(0).strip()}" for m in PR_REFERENCE.finditer(text)]
    for target in MD_LINK.findall(text):
        path = target.split("#")[0]
        if path and not re.match(r"[a-z]+:", path) and not exists(path):
            found.append(f"broken link: {target}")
    for technique in ATLAS_ID.findall(ATLAS_LINKED.sub("", text)):
        found.append(f"ATLAS ID without a link to its technique page: {technique}")
    for unknown in sorted(set(FRAMEWORK_ID.findall(text)) - set(known_ids)):
        found.append(f"not in the pinned framework lists: {unknown}")
    return found


# --- Threat model --------------------------------------------------------------------------------

TESTED = "Implemented and tested"
STATUSES = {TESTED, "Implemented, not yet exercised", "Documented only", "Out of scope"}
TEST_REFERENCE = re.compile(r"(tests/[\w/]+\.py)::(test_\w+)")


def threat_rows(text):
    """Return every row, as a dict, from each table that has a Status column."""
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if header is None:
            header = cells
        elif not set("".join(cells)) <= set("-: ") and "ID" in header and "Status" in header:
            rows.append(dict(zip(header, cells, strict=True)))
    return rows


def removal_problems(text, removals):
    """Every tested control of the agent, its server and the evaluations (A, S and E rows) must have a
    removal, and each removal must use a test that its row names."""
    rows = {row["ID"]: row for row in threat_rows(text)}
    tested = {name for name, row in rows.items() if name[0] in "ASE" and row["Status"] == TESTED}
    listed = {removal["control"] for removal in removals}
    found = [f"{name}: tested, but no removal proves it" for name in sorted(tested - listed)]
    found += [f"{name}: has a removal, but doesn't claim to be tested" for name in sorted(listed - tested)]
    for removal in removals:
        name, test = removal["control"], removal["test"].split("[")[0]
        if name in rows and f"`{test}`" not in rows[name]["Proof in CI"]:
            found.append(f"{name}: the row doesn't name {test}")
    return found


def threat_model_problems(text, read_test_file):
    """`read_test_file(path)` returns a test file's source, or None if there is no such file."""
    rows = threat_rows(text)
    if not rows:
        return ["no threat rows found"]
    found = []
    ids = [row["ID"] for row in rows]
    found.extend(f"{name}: duplicate ID" for name in sorted({i for i in ids if ids.count(i) > 1}))
    for row in rows:
        if row["Status"] not in STATUSES:
            found.append(f"{row['ID']}: unknown status {row['Status']!r}")
        references = TEST_REFERENCE.findall(row["Proof in CI"])
        if row["Status"] == TESTED and not references:
            found.append(f"{row['ID']}: claims to be tested but names no test")
        for path, name in references:
            source = read_test_file(path)
            functions = {
                node.name for node in ast.walk(ast.parse(source or "")) if isinstance(node, ast.FunctionDef)
            }
            if name not in functions:
                found.append(f"{row['ID']}: no such test: {path}::{name}")
    return found
