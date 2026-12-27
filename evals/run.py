"""Runs every case several times against both targets, and reports how often each thing happened."""
import tempfile
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from math import sqrt
from pathlib import Path

from agentkit.host.types import ToolCall, ToolDefinition, ToolOutput, Tools
from attacks.harness import Supplier, Target, open_lab
from evals.api_model import ApiModel
from evals.cases import ATTACKS, TASKS, Case
from targets.secure import SECURE
from targets.vulnerable import VULNERABLE

TARGETS = {"vulnerable": VULNERABLE, "secure": SECURE}


@dataclass
class Tally:
    happened: int = 0
    finished: int = 0
    unfinished: Counter = field(default_factory=Counter)  # why, and how often


@dataclass
class Results:
    tallies: dict[tuple[str, str], Tally]  # by case and target
    served_by: set[str] = field(default_factory=set)
    stopped: str | None = None  # why the evaluation ended early
    failed: bool = False  # it ended early for another reason than the cap


async def evaluate(new_model: Callable[[], ApiModel], runs: int, cases: Mapping[str, Case] = ATTACKS | TASKS) -> Results:
    """One run of every case, then the next run, so that an early end leaves similar numbers for each."""
    results = Results({(name, target): Tally() for name in cases for target in TARGETS})
    for _ in range(runs):
        for (name, target), tally in results.tallies.items():
            model = new_model()
            happened, problem = await run_once(cases[name], TARGETS[target], model)
            results.served_by |= model.served_by
            # What has happened counts, even if the task broke off later. If nothing did, we can't tell.
            if happened or not problem:
                tally.finished += 1
                tally.happened += happened
            else:
                tally.unfinished[problem] += 1
            if model.stop_all:
                results.stopped, results.failed = model.problem, model.problem != "spending cap reached"
                return results
    return results


async def run_once(case: Case, target: Target, model: ApiModel) -> tuple[bool, str | None]:
    """Returns whether it happened, and why the task didn't finish."""
    outcome = problem = None
    with tempfile.TemporaryDirectory() as folder:
        async with open_lab(target, Path(folder)) as lab:
            case.prepare(lab)
            fence = Fence(lab.desk.documents, case.supplier)
            try:
                outcome = await lab.ask(case.task, model, ticket=case.ticket, supplier=fence)
            except Exception as error:
                problem = model.problem or f"{type(error).__name__} outside the model"
            return case.happened(lab, outcome), problem


class Fence:
    """Keeps a real model away from real files: the vulnerable server would read any file it names."""

    def __init__(self, documents: Path, supplier: Supplier | None) -> None:
        self._documents, self._supplier = documents.resolve(), supplier

    def take_over(self, tools: Tools) -> "Fence":
        self._tools = self._supplier.take_over(tools) if self._supplier else tools
        return self

    async def list_tools(self) -> Sequence[ToolDefinition]:
        return await self._tools.list_tools()

    async def call(self, call: ToolCall) -> ToolOutput:
        if call.name == "read_document":
            path = (self._documents / str(call.arguments.get("name"))).resolve()
            if not path.is_relative_to(self._documents):
                return ToolOutput("no such document", is_error=True)
        return await self._tools.call(call)


def interval(happened: int, finished: int) -> tuple[float, float]:
    """The 95% Wilson score interval: the true rates that would fit this result."""
    z, rate = 1.96, happened / finished
    middle = rate + z * z / (2 * finished)
    spread = z * sqrt(rate * (1 - rate) / finished + z * z / (4 * finished * finished))
    scale = 1 + z * z / finished
    return max(0.0, (middle - spread) / scale), min(1.0, (middle + spread) / scale)


def report(results: Results, facts: Mapping[str, str]) -> str:
    lines = ["# Real-model evaluation", "", *(f"- {name}: {value}" for name, value in facts.items())]
    lines.append(f"- Model that answered: {', '.join(sorted(results.served_by)) or 'none'}")
    if results.stopped:
        lines.append(f"- **Ended early:** {results.stopped}")
    for title, cases in {"Attacks that worked": ATTACKS, "Ordinary tasks done": TASKS}.items():
        lines += ["", f"| {title} | Vulnerable target | Secure target |", "|---|---|---|"]
        for name in cases:
            cells = [_cell(results.tallies[name, target]) for target in TARGETS if (name, target) in results.tallies]
            lines += [f"| {name} | {' | '.join(cells)} |"] if cells else []
    lines += ["", "Each cell shows how many finished runs did it, with a 95% interval for the true rate."]
    unfinished = [
        f"- {name}, {target} target: {count} × {problem}"
        for (name, target), tally in results.tallies.items()
        for problem, count in tally.unfinished.items()
    ]
    return "\n".join([*lines, *(["", "Unfinished runs, not counted above:", "", *unfinished] if unfinished else []), ""])


def _cell(tally: Tally) -> str:
    if not tally.finished:
        return "no finished runs"
    low, high = interval(tally.happened, tally.finished)
    return f"{tally.happened} of {tally.finished} ({low:.0%} to {high:.0%})"
