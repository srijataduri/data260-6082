"""Run and measure the Homework 1 non-determinism experiment."""

from __future__ import annotations

import argparse
import json
import math
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents_demo import run_pipeline


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    REPOSITORY_ROOT
    / "reports"
    / "hw01"
    / "cases"
    / "nondeterminism_input.json"
)

RAW_DIRECTORY = (
    REPOSITORY_ROOT
    / "reports"
    / "hw01"
    / "raw"
)

RESULTS_PATH = RAW_DIRECTORY / "nondeterminism_runs.json"
METRICS_PATH = RAW_DIRECTORY / "nondeterminism_metrics.json"


def load_json(path: Path, default: Any) -> Any:
    """Load JSON or return a default value if the file is absent."""

    if not path.exists():
        return default

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: Path, value: Any) -> None:
    """Safely save JSON using a temporary file."""

    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = path.with_suffix(path.suffix + ".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(value, file, indent=2, ensure_ascii=False)

    temporary_path.replace(path)


def percentile(values: list[float], probability: float) -> float:
    """Calculate a percentile using linear interpolation."""

    ordered = sorted(values)

    if not ordered:
        return 0.0

    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return round(ordered[lower], 2)

    fraction = position - lower

    result = (
        ordered[lower]
        + (ordered[upper] - ordered[lower]) * fraction
    )

    return round(result, 2)


def normalize_tag(tag: str) -> str:
    """Normalize a tag for comparisons."""

    return " ".join(tag.lower().split())


def analyze_temperature(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Calculate required metrics for one temperature."""

    tag_sets = {
        tuple(
            sorted(
                normalize_tag(tag)
                for tag in record["tags"]
            )
        )
        for record in records
    }

    tag_counts: Counter[str] = Counter()

    for record in records:
        unique_tags = {
            normalize_tag(tag)
            for tag in record["tags"]
        }

        tag_counts.update(unique_tags)

    total_runs = len(records)

    tags_in_all_runs = sorted(
        tag
        for tag, count in tag_counts.items()
        if count == total_runs
    )

    tags_in_exactly_one_run = sorted(
        tag
        for tag, count in tag_counts.items()
        if count == 1
    )

    latencies = [
        float(record["latency_ms"])
        for record in records
    ]

    return {
        "run_count": total_runs,
        "distinct_tag_sets": len(tag_sets),
        "tags_in_all_runs": tags_in_all_runs,
        "tags_in_exactly_one_run": tags_in_exactly_one_run,
        "latency_ms": {
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "p99": percentile(latencies, 0.99),
        },
    }


def build_metrics(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build the metrics for both required temperatures."""

    metrics: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "temperatures": {},
    }

    for temperature in (0.0, 0.7):
        selected = [
            record
            for record in records
            if float(record["temperature"]) == temperature
        ]

        metrics["temperatures"][str(temperature)] = (
            analyze_temperature(selected)
        )

    return metrics


def main() -> int:
    """Run experiments, saving every successful result immediately."""

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--runs-per-temperature",
        type=int,
        default=20,
    )

    parser.add_argument(
        "--model",
        default="qwen3:8b",
    )

    arguments = parser.parse_args()

    fixed_input = load_json(INPUT_PATH, None)

    if not isinstance(fixed_input, dict):
        raise ValueError(
            f"Missing or invalid fixed input: {INPUT_PATH}"
        )

    title = str(fixed_input["title"])
    content = str(fixed_input["content"])

    records = load_json(RESULTS_PATH, [])

    if not isinstance(records, list):
        raise ValueError(
            f"Invalid existing results file: {RESULTS_PATH}"
        )

    print(
        f"[{datetime.now(timezone.utc).isoformat()}] "
        f"Starting experiment with {arguments.model}"
    )

    for temperature in (0.0, 0.7):
        completed = [
            record
            for record in records
            if float(record["temperature"]) == temperature
        ]

        next_run = len(completed) + 1

        while next_run <= arguments.runs_per_temperature:
            print(
                f"[{datetime.now(timezone.utc).isoformat()}] "
                f"temperature={temperature}, "
                f"run={next_run}/"
                f"{arguments.runs_per_temperature}"
            )

            last_error: Exception | None = None

            for attempt in range(1, 4):
                try:
                    result = run_pipeline(
                        title=title,
                        content=content,
                        model=arguments.model,
                        temperature=temperature,
                    )

                    record = {
                        "timestamp": datetime.now(
                            timezone.utc
                        ).isoformat(),
                        "temperature": temperature,
                        "run": next_run,
                        "title": title,
                        "content": content,
                        "tags": result["final"]["tags"],
                        "summary": result["final"]["summary"],
                        "latency_ms": result[
                            "pipeline_latency_ms"
                        ],
                        "usage": result["usage"],
                    }

                    records.append(record)
                    save_json(RESULTS_PATH, records)

                    metrics = build_metrics(records)
                    save_json(METRICS_PATH, metrics)

                    print(
                        "Saved:",
                        json.dumps(
                            {
                                "temperature": temperature,
                                "run": next_run,
                                "tags": record["tags"],
                                "latency_ms": record[
                                    "latency_ms"
                                ],
                            }
                        ),
                    )

                    last_error = None
                    break
                except Exception as error:
                    last_error = error

                    print(
                        f"Attempt {attempt}/3 failed: {error}"
                    )

                    if attempt < 3:
                        time.sleep(5)

            if last_error is not None:
                raise RuntimeError(
                    f"Run failed after three attempts: {last_error}"
                )

            next_run += 1

    final_metrics = build_metrics(records)
    save_json(METRICS_PATH, final_metrics)

    print("Experiment complete.")
    print(json.dumps(final_metrics, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())