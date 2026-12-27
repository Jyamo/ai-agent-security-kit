"""Ask a real model. This costs money.

    PYTHONPATH=src uv run --locked python -m evals --model MODEL --input-price DOLLARS --output-price DOLLARS

The exit code says whether the evaluation ran, never whether the results are good.
"""
import argparse
import asyncio
import logging
import os
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import anthropic

from evals.api_model import ApiModel
from evals.budget import MAX_CAP, Budget
from evals.run import evaluate, report


def arguments(given: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m evals", description="Ask a real model. This costs money.")
    parser.add_argument("--model", required=True, help="the provider's ID for the model")
    parser.add_argument("--input-price", required=True, type=Decimal, help="US dollars for a million input tokens")
    parser.add_argument("--output-price", required=True, type=Decimal, help="US dollars for a million output tokens")
    parser.add_argument("--runs", type=int, default=5, help="runs of each case against each target (default: 5)")
    parser.add_argument("--cap", type=Decimal, default=Decimal(1), help=f"US dollars; default 1, at most {MAX_CAP}")
    parser.add_argument("--report", type=Path, help="also add the report to this file")
    chosen = parser.parse_args(given)
    if chosen.runs < 1:
        parser.error("--runs must be at least 1")
    return chosen


async def main(chosen: argparse.Namespace) -> int:
    logging.disable(logging.INFO)  # the MCP library logs every request
    budget = Budget(chosen.cap, chosen.input_price, chosen.output_price)
    # No automatic retries: a retry could be billed without being counted.
    async with anthropic.AsyncAnthropic(max_retries=0, timeout=120) as client:
        results = await evaluate(lambda: ApiModel(client, chosen.model, budget), chosen.runs)
    text = report(results, {
        "Date": f"{datetime.now(UTC):%Y-%m-%d}",
        "Commit": os.environ.get("GITHUB_SHA", "local copy"),
        "Model asked for": chosen.model,
        "Runs planned for each cell": str(chosen.runs),
        "Cost, at most": f"${budget.spent:.2f} of ${budget.cap} (at the prices given: "
        f"${chosen.input_price} in, ${chosen.output_price} out)",
    })
    print(text)
    if chosen.report:
        with chosen.report.open("a") as file:
            file.write(text)
    nothing_finished = not any(tally.finished for tally in results.tallies.values())
    return 1 if results.failed or nothing_finished else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(arguments())))
