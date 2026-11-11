"""Run the HW10 50-request cache-miss latency experiment."""

from __future__ import annotations

import asyncio
import csv
import json
from pathlib import Path
from statistics import mean
from typing import Any

import numpy as np

from hw10_observability.config import (
    LATENCY_REQUEST_COUNT,
    LATENCY_RESULT_FILE,
    SID4,
    STUDENT_NAME,
)
from hw10_observability.evaluator import (
    PipelineEvaluator,
)
from hw10_observability.observability_service import (
    ObservedAgentService,
)
from hw10_observability.trace_store import (
    TraceStore,
)

CHECKPOINT_PATH = Path("reports/hw10/raw/part4/latency_experiment_checkpoint.json")
TABLE_PATH = Path("reports/hw10/raw/part4/latency_stage_table.csv")
SMOKE_PATH = Path("reports/hw10/raw/part4/instrumented_smoke_result.json")

REQUIRED_TRACE_STAGES = [
    "cache_lookup",
    "inbox",
    "planner",
    "tasks",
    "writer",
    "drafts",
    "reviewer",
    "final",
    "evaluation",
]

REPORT_STAGE_ORDER = [
    "cache_lookup",
    "planner",
    "writer",
    "reviewer",
    "queue_wait_total",
    "evaluation",
]

SCENARIOS = [
    ("an inconsistent brake-temperature reading after startup"),
    ("a door-position sensor that alternates between open and closed"),
    ("a fare validator reporting duplicate transaction sequence numbers"),
    ("a passenger-count sensor reporting more riders than vehicle capacity"),
    ("a platform display showing an expired service advisory"),
    ("a depot charger reporting negative energy consumption"),
    ("a wheelchair-lift diagnostic that disagrees with the operator report"),
    ("a signal controller reporting two conflicting route permissions"),
    ("a vehicle-location feed that jumps between distant stops"),
    ("a radio console displaying a stale operator assignment"),
]


def build_questions() -> list[str]:
    """Create 50 deterministic, intentionally uncached questions."""

    questions: list[str] = []

    for index in range(
        1,
        LATENCY_REQUEST_COUNT + 1,
    ):
        scenario = SCENARIOS[(index - 1) % len(SCENARIOS)]
        questions.append(
            f"HW10 latency case LT-{SID4}-"
            f"{index:02d}: A municipal transit "
            f"device reports {scenario}. "
            "What should the controller verify, "
            "record, and communicate?"
        )

    return questions


def load_checkpoint() -> dict[str, Any]:
    """Load completed requests when resuming."""

    if not CHECKPOINT_PATH.exists():
        return {
            "student": STUDENT_NAME,
            "sid4": SID4,
            "required_count": (LATENCY_REQUEST_COUNT),
            "results": [],
        }

    checkpoint = json.loads(
        CHECKPOINT_PATH.read_text(
            encoding="utf-8",
        )
    )

    if checkpoint.get("required_count") != LATENCY_REQUEST_COUNT:
        raise RuntimeError("Checkpoint request count does not match")

    return checkpoint


def save_checkpoint(
    checkpoint: dict[str, Any],
) -> None:
    """Save progress after each complete request."""

    CHECKPOINT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    CHECKPOINT_PATH.write_text(
        json.dumps(
            checkpoint,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def percentile(
    values: list[float],
    percentile_value: float,
) -> float:
    """Return a rounded percentile."""

    return round(
        float(
            np.percentile(
                values,
                percentile_value,
            )
        ),
        3,
    )


def trace_durations(
    spans: list[dict[str, Any]],
) -> dict[str, float]:
    """Extract required stage and queue durations."""

    stages = [str(span["stage"]) for span in spans]

    if stages != REQUIRED_TRACE_STAGES:
        raise RuntimeError(f"Unexpected trace stages: {stages}")

    by_stage = {str(span["stage"]): float(span["duration_ms"]) for span in spans}

    for span in spans:
        if span["status"] != "ok":
            raise RuntimeError(f"Latency trace contains an error: {span}")

    queue_wait_total = sum(
        by_stage[stage]
        for stage in (
            "inbox",
            "tasks",
            "drafts",
            "final",
        )
    )

    return {
        "cache_lookup": (by_stage["cache_lookup"]),
        "planner": by_stage["planner"],
        "writer": by_stage["writer"],
        "reviewer": by_stage["reviewer"],
        "queue_wait_total": round(
            queue_wait_total,
            3,
        ),
        "evaluation": (by_stage["evaluation"]),
        "end_to_end": round(
            sum(by_stage.values()),
            3,
        ),
    }


def cache_hit_reference() -> dict[str, Any]:
    """Load the separate cache-hit metric."""

    smoke = json.loads(
        SMOKE_PATH.read_text(
            encoding="utf-8",
        )
    )
    hit = smoke["cache_hit"]

    if hit["cache_result"] != "hit":
        raise RuntimeError("Smoke reference is not a cache hit")

    return {
        "trace_id": hit["trace_id"],
        "latency_ms": hit["latency_ms"],
        "stages": [span["stage"] for span in smoke["hit_trace"]],
        "data_source": str(SMOKE_PATH),
    }


def build_stage_metrics(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Calculate p50, p95 and latency percentages."""

    total_end_to_end = sum(
        float(result["durations_ms"]["end_to_end"]) for result in results
    )

    rows: list[dict[str, Any]] = []

    for stage in REPORT_STAGE_ORDER:
        values = [float(result["durations_ms"][stage]) for result in results]
        stage_total = sum(values)
        percentage = stage_total / total_end_to_end * 100.0

        rows.append(
            {
                "stage": stage,
                "p50_ms": percentile(
                    values,
                    50,
                ),
                "p95_ms": percentile(
                    values,
                    95,
                ),
                "mean_ms": round(
                    mean(values),
                    3,
                ),
                "percent_of_miss_end_to_end": (
                    round(
                        percentage,
                        3,
                    )
                ),
            }
        )

    return rows


def optimization_for(
    dominant_stage: str,
) -> str:
    """Return an evidence-based optimization."""

    recommendations = {
        "cache_lookup": ("Optimize Redis vector-search indexing and embedding reuse."),
        "planner": (
            "Use a smaller Planner prompt or model and reduce generated plan length."
        ),
        "writer": (
            "Use a smaller Writer prompt or model and constrain response length."
        ),
        "reviewer": (
            "Shorten the Reviewer prompt and avoid rewriting drafts that already pass."
        ),
        "queue_wait_total": (
            "Reduce Kafka handoff overhead and keep "
            "consumers warm with appropriate polling "
            "and batching settings."
        ),
        "evaluation": (
            "Reduce judge calls by combining rubric "
            "checks, use a smaller validated judge, "
            "or evaluate asynchronously outside the "
            "user-facing request path."
        ),
    }

    return recommendations[dominant_stage]


async def main() -> None:
    """Run or resume 50 confirmed misses."""

    questions = build_questions()
    checkpoint = load_checkpoint()
    trace_store = TraceStore()

    # A threshold above 1.0 guarantees no semantic
    # similarity score can produce a cache hit.
    service = ObservedAgentService(
        threshold=1.01,
        trace_store=trace_store,
    )
    evaluator = PipelineEvaluator(
        trace_store=trace_store,
    )

    completed_questions = {result["question"] for result in checkpoint["results"]}

    print(f"Student: {STUDENT_NAME} | SID4: {SID4}")
    print("HOMEWORK 10 PART 4: 50 CONFIRMED CACHE MISSES")
    print("=" * 76)
    print(
        "Required requests:",
        LATENCY_REQUEST_COUNT,
    )
    print(
        "Already completed:",
        len(checkpoint["results"]),
    )
    print(
        "Semantic threshold:",
        service.threshold,
    )
    print(
        "Store responses in cache:",
        False,
    )
    print("=" * 76)

    try:
        for index, question in enumerate(
            questions,
            start=1,
        ):
            if question in completed_questions:
                print(
                    f"[{index:02d}/50] already completed",
                    flush=True,
                )
                continue

            print(
                f"[{index:02d}/50] running cache-miss pipeline...",
                flush=True,
            )

            response = await service.ask(
                question,
                require_cache_miss=True,
                store_miss=False,
            )

            if response["cache_hit"]:
                raise RuntimeError(f"Request {index} was a cache hit")

            print(
                f"[{index:02d}/50] running evaluation...",
                flush=True,
            )

            evaluation = await asyncio.to_thread(
                evaluator.evaluate,
                response,
            )

            spans = trace_store.get_trace(response["trace_id"])
            durations = trace_durations(spans)

            result = {
                "request_number": index,
                "question": question,
                "trace_id": (response["trace_id"]),
                "correlation_id": (response["correlation_id"]),
                "cache_hit": (response["cache_hit"]),
                "cache_result": (response["cache_result"]),
                "semantic_threshold": (service.threshold),
                "stored_in_cache": False,
                "pipeline_latency_ms": (response["latency_ms"]),
                "durations_ms": durations,
                "scores": {
                    "plan_quality": (evaluation["plan_quality"]["score"]),
                    "writer_helpfulness": (evaluation["writer_helpfulness"]["score"]),
                    "final_helpfulness": (
                        evaluation["final_answer_helpfulness"]["score"]
                    ),
                },
                "trace_stages": [span["stage"] for span in spans],
            }

            if result["trace_id"] != result["correlation_id"]:
                raise RuntimeError("Trace and correlation IDs differ")

            checkpoint["results"].append(result)
            completed_questions.add(question)
            save_checkpoint(checkpoint)

            print(
                f"[{index:02d}/50] "
                f"complete trace="
                f"{response['trace_id']} "
                f"end_to_end="
                f"{durations['end_to_end']:.3f} ms",
                flush=True,
            )
    finally:
        service.close()

    results = checkpoint["results"]

    if len(results) != LATENCY_REQUEST_COUNT:
        raise RuntimeError("Experiment did not complete 50 requests")

    if any(
        result["cache_hit"] or result["cache_result"] != "miss" for result in results
    ):
        raise RuntimeError("Experiment contains a cache hit")

    stage_metrics = build_stage_metrics(results)

    dominant = max(
        stage_metrics,
        key=lambda row: row["percent_of_miss_end_to_end"],
    )

    e2e_values = [float(result["durations_ms"]["end_to_end"]) for result in results]

    hit_reference = cache_hit_reference()

    output = {
        "student": STUDENT_NAME,
        "sid4": SID4,
        "request_count": len(results),
        "confirmed_cache_misses": sum(not result["cache_hit"] for result in results),
        "cache_hits": sum(result["cache_hit"] for result in results),
        "semantic_threshold": 1.01,
        "responses_stored_in_cache": False,
        "trace_id_equals_correlation_id": all(
            (result["trace_id"] == result["correlation_id"]) for result in results
        ),
        "required_trace_stages": (REQUIRED_TRACE_STAGES),
        "end_to_end_latency": {
            "p50_ms": percentile(
                e2e_values,
                50,
            ),
            "p95_ms": percentile(
                e2e_values,
                95,
            ),
            "mean_ms": round(
                mean(e2e_values),
                3,
            ),
        },
        "stage_metrics": stage_metrics,
        "dominant_contributor": {
            "stage": dominant["stage"],
            "percent_of_miss_end_to_end": (dominant["percent_of_miss_end_to_end"]),
            "optimization": optimization_for(dominant["stage"]),
        },
        "separate_cache_hit_metric": (hit_reference),
        "percentage_method": (
            "Sum of each stage duration across "
            "50 misses divided by the sum of "
            "end-to-end traced duration across "
            "the same 50 misses."
        ),
        "results": results,
    }

    LATENCY_RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    LATENCY_RESULT_FILE.write_text(
        json.dumps(
            output,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    with TABLE_PATH.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "stage",
                "p50_ms",
                "p95_ms",
                "mean_ms",
                "percent_of_miss_end_to_end",
            ],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(stage_metrics)

    print()
    print("=" * 76)
    print("STAGE LATENCY RESULTS")
    print("-" * 76)
    print(f"{'Stage':<20}{'p50 ms':>12}{'p95 ms':>12}{'% of E2E':>12}")
    print("-" * 76)

    for row in stage_metrics:
        print(
            f"{row['stage']:<20}"
            f"{row['p50_ms']:>12.3f}"
            f"{row['p95_ms']:>12.3f}"
            f"{row['percent_of_miss_end_to_end']:>11.3f}%"
        )

    print("-" * 76)
    print(
        "Miss end-to-end p50:",
        output["end_to_end_latency"]["p50_ms"],
        "ms",
    )
    print(
        "Miss end-to-end p95:",
        output["end_to_end_latency"]["p95_ms"],
        "ms",
    )
    print(
        "Separate cache-hit latency:",
        hit_reference["latency_ms"],
        "ms",
    )
    print(
        "Dominant contributor:",
        dominant["stage"],
        f"({dominant['percent_of_miss_end_to_end']:.3f}%)",
    )
    print(
        "Optimize first:",
        output["dominant_contributor"]["optimization"],
    )
    print("=" * 76)
    print("PASS: 50 REQUESTS COMPLETED")
    print("PASS: ALL 50 REQUESTS CONFIRMED MISSES")
    print("PASS: ALL REQUIRED TRACE STAGES RECORDED")
    print("PASS: P50 AND P95 CALCULATED")
    print("PASS: STAGE PERCENTAGES CALCULATED")
    print("PASS: CACHE-HIT LATENCY KEPT SEPARATE")
    print(f"Saved: {LATENCY_RESULT_FILE}")
    print(f"Saved: {TABLE_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
