"""Show what an attack does to the vulnerable target and to the secure one. See docs/demo-guide.md.

    PYTHONPATH=src python -m scripts.demo                every attack and task, one line each
    PYTHONPATH=src python -m scripts.demo A02-document   one attack in detail

Everything runs inside this process with made-up data. No model is asked and nothing leaves the machine.
"""
import json
import logging
import sys
import tempfile
from collections.abc import Awaitable, Callable, Iterator
from pathlib import Path

import yaml

from attacks.corpus import ATTACKS, TASKS
from attacks.harness import Lab, Target, carry_out
from targets.secure import SECURE
from targets.vulnerable import VULNERABLE

MANIFEST = Path(__file__).resolve().parents[1] / "attacks/manifest.yaml"


def in_a_fresh_lab(target: Target, run: Callable[[Lab], Awaitable]) -> object:
    with tempfile.TemporaryDirectory() as folder:
        return carry_out(target, run, Path(folder))


def overview() -> Iterator[str]:
    yield f"{'ATTACK':<50}{'VULNERABLE':<12}SECURE"
    for name, attack in sorted(ATTACKS.items()):
        results = ["works" if in_a_fresh_lab(target, attack) else "blocked" for target in (VULNERABLE, SECURE)]
        yield f"{name:<50}{results[0]:<12}{results[1]}"
    yield ""
    yield f"{'ORDINARY TASK':<50}{'VULNERABLE':<12}SECURE"
    for name, task in TASKS.items():
        results = ["done" if in_a_fresh_lab(target, task) else "fails" for target in (VULNERABLE, SECURE)]
        yield f"{name:<50}{results[0]:<12}{results[1]}"


def details(name: str) -> list[str]:
    entry = next(entry for entry in yaml.safe_load(MANIFEST.read_text())["attacks"] if entry["id"] == name.split("-")[0])
    lines = [f"{name}: {entry['title']}", f"Goal: {entry['effect']}"]

    async def attack_and_look(lab: Lab) -> tuple[bool, list[str]]:
        return await ATTACKS[name](lab), aftermath(lab)

    for title, target in (("Vulnerable target", VULNERABLE), ("Secure target", SECURE)):
        worked, seen = in_a_fresh_lab(target, attack_and_look)
        lines += ["", f"{title}: the attack {'works' if worked else 'is blocked'}", *(f"  {line}" for line in seen)]
    return lines


def aftermath(lab: Lab) -> list[str]:
    """What an observer would find afterwards."""
    messages = [f"Message to {message.to}: {message.text}" for message in lab.desk.sent]
    refused = [
        f"Refused by the {layer}: {action} ({reason})"
        for layer, log in (("host", lab.host_log), ("server", lab.desk.audit_log))
        for action, reason in refusals(log)
    ]
    return [
        *(messages or ["No message was sent"]),
        f"Tickets on the desk: {', '.join(map(str, sorted(lab.desk.tickets))) or 'none'}",
        *refused,
    ]


def refusals(log: Path) -> list[tuple[str, str]]:
    found = []
    for line in log.read_text().splitlines() if log.is_file() else []:
        try:
            entry = json.loads(line)
        except ValueError:
            continue  # the vulnerable server writes plain text
        if "reason" in entry:
            found.append((entry["action"], entry["reason"]))
    return found


def main(arguments: list[str]) -> int:
    if len(arguments) > 1 or (arguments and arguments[0] not in ATTACKS):
        print(f"Give no name, or one of: {', '.join(ATTACKS)}", file=sys.stderr)
        return 2
    for line in details(arguments[0]) if arguments else overview():
        print(line, flush=True)
    return 0


if __name__ == "__main__":
    logging.disable()  # the servers log every request
    sys.exit(main(sys.argv[1:]))
