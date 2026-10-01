"""Run the reproducible HW5 Part 3 retry experiment."""

from __future__ import annotations

import asyncio
import json
import math
import random
from pathlib import Path
from statistics import mean
from typing import Any

from hw5_mcp.retry_policy import (
    VERIFY_SEED,
    TemporaryOperationError,
    execute_with_retry,
)


CALLS_PER_RATE = 50
FAILURE_RATES = (
    0.0,
    0.2,
    0.5,
)

RAW_OUTPUT_PATH = Path(
    "reports/hw05/raw/part3_retry_calls.json"
)

SUMMARY_OUTPUT_PATH = Path(
    "reports/hw05/raw/part3_retry_metrics.json"
)


def percentile_99(values: list[float]) -> float:
    """Return the nearest-rank 99th percentile."""

    ordered = sorted(values)
    rank = math.ceil(0.99 * len(ordered))
    return ordered[rank - 1]


async def run_one_call(
    *,
    call_number: int,
    failure_rate: float,
    generator: random.Random,
) -> dict[str, Any]:
    """Run one simulated storage call through the retry policy."""

    random_draws: list[float] = []

    async def storage_operation() -> dict[str, Any]:
        draw = generator.random()
        random_draws.append(round(draw, 8))

        if draw < failure_rate:
            raise TemporaryOperationError(
                "reproducibly injected storage failure"
            )

        return {
            "record_id": call_number,
            "status": "storage read succeeded",
        }

    result = await execute_with_retry(
        storage_operation,
        operation_name=(
            f"rate_{int(failure_rate * 100)}"
            f"_call_{call_number:02d}"
        ),
    )

    return {
        "verify_seed": VERIFY_SEED,
        "failure_rate": failure_rate,
        "call_number": call_number,
        "random_draws": random_draws,
        "ok": result["ok"],
        "attempts": result["data"]["attempts"],
        "latency_ms": result["data"]["latency_ms"],
        "error": result["error"],
    }


async def run_rate(
    failure_rate: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run 50 calls for one injected failure rate."""

    generator = random.Random(VERIFY_SEED)
    calls: list[dict[str, Any]] = []

    for call_number in range(1, CALLS_PER_RATE + 1):
        call = await run_one_call(
            call_number=call_number,
            failure_rate=failure_rate,
            generator=generator,
        )
        calls.append(call)

    successful_calls = sum(
        1 for call in calls if call["ok"]
    )

    latencies = [
        float(call["latency_ms"])
        for call in calls
    ]

    metrics = {
        "verify_seed": VERIFY_SEED,
        "failure_rate": failure_rate,
        "calls": len(calls),
        "successful_calls": successful_calls,
        "failed_calls": len(calls) - successful_calls,
        "success_rate_percent": round(
            successful_calls / len(calls) * 100,
            2,
        ),
        "mean_latency_ms": round(
            mean(latencies),
            3,
        ),
        "p99_latency_ms": round(
            percentile_99(latencies),
            3,
        ),
    }

    return calls, metrics


async def main() -> None:
    """Run all 150 calls and save raw and summarized results."""

    all_calls: list[dict[str, Any]] = []
    all_metrics: list[dict[str, Any]] = []

    for failure_rate in FAILURE_RATES:
        calls, metrics = await run_rate(failure_rate)
        all_calls.extend(calls)
        all_metrics.append(metrics)

    assert len(all_calls) == 150
    assert len(all_metrics) == 3

    RAW_OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    RAW_OUTPUT_PATH.write_text(
        json.dumps(all_calls, indent=2) + "\n",
        encoding="utf-8",
    )

    SUMMARY_OUTPUT_PATH.write_text(
        json.dumps(all_metrics, indent=2) + "\n",
        encoding="utf-8",
    )

    print("HW5 Part 3 Retry Experiment")
    print(f"VERIFY_SEED: {VERIFY_SEED}")
    print(f"Calls per rate: {CALLS_PER_RATE}")
    print(f"Total calls: {len(all_calls)}")
    print()

    print(
        "Failure rate | Success rate | "
        "Mean latency (ms) | p99 latency (ms)"
    )
    print("-" * 68)

    for metrics in all_metrics:
        print(
            f"{metrics['failure_rate'] * 100:>11.0f}% | "
            f"{metrics['success_rate_percent']:>11.2f}% | "
            f"{metrics['mean_latency_ms']:>17.3f} | "
            f"{metrics['p99_latency_ms']:>16.3f}"
        )

    print()
    print(
        "Raw calls saved to:",
        RAW_OUTPUT_PATH,
    )
    print(
        "Metrics saved to:",
        SUMMARY_OUTPUT_PATH,
    )
    print(
        "PASS: Saved 150 reproducible retry calls."
    )


if __name__ == "__main__":
    asyncio.run(main())