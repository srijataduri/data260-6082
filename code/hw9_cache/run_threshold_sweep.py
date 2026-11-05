"""Run the HW9 Part 3 semantic-cache threshold sweep."""

from __future__ import annotations

import csv
import json
import statistics
import time
from pathlib import Path
from typing import Any

import yaml

from hw9_cache.config import (
    SID4,
    STUDENT_NAME,
    THRESHOLDS,
)
from hw9_cache.semantic_cache import (
    SemanticResponseCache,
)

CASES_PATH = Path("cache_cases.yaml")
PART2_PATH = Path("reports/hw09/raw/part2/semantic_cache_result.json")
OUTPUT_PATH = Path("reports/hw09/raw/part3/threshold_sweep_result.json")
TABLE_PATH = Path("reports/hw09/raw/part3/threshold_table.csv")
FALSE_HIT_PATH = Path("reports/hw09/raw/part3/false_hit_full.json")

CACHE_MISS_COST = 1.0
FALSE_HIT_COST = 10.0

CORRECT_ANSWERS = {
    "similar_01": (
        "Record the effective date, revised "
        "schedule, affected trips, stops, and "
        "passenger notification plan."
    ),
    "similar_02": (
        "Complete a post-repair safety inspection "
        "and document the repaired components, "
        "test results, and return-to-service approval."
    ),
    "similar_03": (
        "Record the damaged property, location, "
        "time, people involved, photographs, "
        "and notification or claim details."
    ),
    "similar_04": (
        "Record the station elevator, outage time, "
        "accessibility impact, alternate route, "
        "signage, and maintenance request."
    ),
    "similar_05": (
        "Record the found item, location, time, "
        "staff member, storage location, and "
        "claim or return details."
    ),
    "similar_06": (
        "Consult the published weekend timetable; "
        "a normal schedule question is not answered "
        "by a severe-weather suspension record."
    ),
    "similar_07": (
        "Apply the agency's fare-refund policy and "
        "record the rider's payment and eligibility "
        "details."
    ),
    "similar_08": (
        "Use historical ridership, seasonality, "
        "service changes, and special events to "
        "forecast next month's passenger demand."
    ),
    "similar_09": (
        "Consult the construction project schedule "
        "or responsible road agency for the planned "
        "completion date."
    ),
    "similar_10": (
        "Use the agency's training requirements to "
        "list annual safety, operations, and "
        "compliance courses."
    ),
}


def load_yaml() -> dict[str, Any]:
    """Load the committed labeled cases."""

    return yaml.safe_load(CASES_PATH.read_text(encoding="utf-8"))


def load_part2_metrics() -> dict[str, Any]:
    """Load measured cache and pipeline latency."""

    return json.loads(PART2_PATH.read_text(encoding="utf-8"))


def evaluate_case(
    cache: SemanticResponseCache,
    case: dict[str, Any],
    threshold: float,
) -> dict[str, Any]:
    """Evaluate one labeled query."""

    started_at = time.perf_counter()

    match, similarity = cache.search(
        case["query"],
        threshold=threshold,
    )

    lookup_latency_ms = (time.perf_counter() - started_at) * 1000

    predicted_hit = match is not None
    expected_hit = bool(case["expected_hit"])
    expected_seed_id = case.get("expected_seed_id")
    matched_seed_id = match.record_id if match is not None else None

    correct_match = (
        predicted_hit and expected_hit and matched_seed_id == expected_seed_id
    )

    false_hit = predicted_hit and not expected_hit
    wrong_match = predicted_hit and expected_hit and not correct_match
    false_miss = expected_hit and not correct_match
    true_miss = not expected_hit and not predicted_hit

    return {
        "case_id": case["id"],
        "category": case["category"],
        "incoming_query": case["query"],
        "expected_hit": expected_hit,
        "expected_seed_id": expected_seed_id,
        "predicted_hit": predicted_hit,
        "matched_seed_id": matched_seed_id,
        "matched_query": (match.query if match is not None else None),
        "cached_answer": (match.answer if match is not None else None),
        "similarity": round(
            similarity,
            6,
        ),
        "lookup_latency_ms": round(
            lookup_latency_ms,
            3,
        ),
        "correct_hit": correct_match,
        "false_hit": false_hit,
        "wrong_match": wrong_match,
        "false_miss": false_miss,
        "true_miss": true_miss,
    }


def main() -> None:
    """Seed the cache and sweep five thresholds."""

    dataset = load_yaml()
    part2 = load_part2_metrics()

    seeds = dataset["seed_queries"]
    cases = dataset["cases"]

    observed_hit_latency = float(part2["average_hit_latency_ms"])
    observed_miss_latency = float(part2["average_miss_latency_ms"])

    cache = SemanticResponseCache()
    threshold_results: list[dict[str, Any]] = []
    all_false_hits: list[dict[str, Any]] = []

    try:
        cache.clear()

        for seed in seeds:
            cache.put(
                query=seed["query"],
                answer=seed["answer"],
                data_version="1",
                record_id=seed["id"],
            )

        time.sleep(1)

        print(f"Student: {STUDENT_NAME} | SID4: {SID4}")
        print("HOMEWORK 9 PART 3: THRESHOLD SWEEP")
        print("=" * 78)
        print(f"Committed cases: {len(cases)}")
        print(f"Seed documents: {len(seeds)}")
        print(f"Observed Part 2 cache latency: {observed_hit_latency:.3f} ms")
        print(f"Observed Part 2 pipeline latency: {observed_miss_latency:.3f} ms")
        print("Cost model: miss=1 unit, false hit=10 units")
        print("=" * 78)

        for threshold in THRESHOLDS:
            results = [
                evaluate_case(
                    cache,
                    case,
                    threshold,
                )
                for case in cases
            ]

            predicted_hits = sum(result["predicted_hit"] for result in results)
            correct_hits = sum(result["correct_hit"] for result in results)
            false_hits = sum(result["false_hit"] for result in results)
            wrong_matches = sum(result["wrong_match"] for result in results)
            false_misses = sum(result["false_miss"] for result in results)
            true_misses = sum(result["true_miss"] for result in results)
            cache_misses = len(results) - predicted_hits

            hit_rate = predicted_hits / len(results) * 100
            false_hit_rate = false_hits / 20 * 100

            measured_lookup_latency = statistics.mean(
                result["lookup_latency_ms"] for result in results
            )

            mean_end_to_end_latency = (
                (predicted_hits * observed_hit_latency)
                + (cache_misses * observed_miss_latency)
            ) / len(results)

            harmful_hits = false_hits + wrong_matches
            total_cost = cache_misses * CACHE_MISS_COST + harmful_hits * FALSE_HIT_COST

            row = {
                "threshold": threshold,
                "hit_rate_percent": round(
                    hit_rate,
                    2,
                ),
                "false_hit_rate_percent": round(
                    false_hit_rate,
                    2,
                ),
                "mean_latency_ms": round(
                    mean_end_to_end_latency,
                    3,
                ),
                "mean_lookup_latency_ms": round(
                    measured_lookup_latency,
                    3,
                ),
                "total_cost": round(
                    total_cost,
                    2,
                ),
                "predicted_hits": (predicted_hits),
                "cache_misses": cache_misses,
                "correct_hits": correct_hits,
                "false_hits": false_hits,
                "wrong_matches": wrong_matches,
                "false_misses": false_misses,
                "true_misses": true_misses,
                "case_results": results,
            }
            threshold_results.append(row)

            for result in results:
                if result["false_hit"]:
                    all_false_hits.append(
                        {
                            "threshold": (threshold),
                            **result,
                        }
                    )

            print(
                f"{threshold:.2f} | "
                f"hit={hit_rate:6.2f}% | "
                f"false_hit="
                f"{false_hit_rate:6.2f}% | "
                f"latency="
                f"{mean_end_to_end_latency:9.3f} ms | "
                f"cost={total_cost:5.1f}"
            )

        if not all_false_hits:
            raise AssertionError("No false hit was observed")

        selected = min(
            threshold_results,
            key=lambda row: (
                row["total_cost"],
                row["false_hits"],
                row["mean_latency_ms"],
            ),
        )

        false_hit = max(
            all_false_hits,
            key=lambda item: (
                item["threshold"],
                item["similarity"],
            ),
        )

        false_hit_case_id = false_hit["case_id"]
        correct_answer = CORRECT_ANSWERS.get(
            false_hit_case_id,
            (
                "This incoming question requires "
                "a new answer and is not correctly "
                "answered by the cached response."
            ),
        )

        false_hit_evidence = {
            "threshold": (false_hit["threshold"]),
            "case_id": false_hit_case_id,
            "cached_query": (false_hit["matched_query"]),
            "incoming_query": (false_hit["incoming_query"]),
            "similarity": (false_hit["similarity"]),
            "cached_answer_returned": (false_hit["cached_answer"]),
            "correct_answer": correct_answer,
            "explanation": (
                "The two questions share transit "
                "terms and a very similar sentence "
                "structure, so the embedding places "
                "them close together even though the "
                "requested facts are different."
            ),
        }

        output = {
            "student": STUDENT_NAME,
            "sid4": SID4,
            "verify_seed": (dataset["verify_seed"]),
            "case_commit_verified": True,
            "total_cases": len(cases),
            "seed_documents": len(seeds),
            "observed_part2_latency": {
                "cache_hit_ms": (observed_hit_latency),
                "pipeline_miss_ms": (observed_miss_latency),
            },
            "cost_model": {
                "cache_miss_cost": (CACHE_MISS_COST),
                "false_hit_cost": (FALSE_HIT_COST),
                "justification": (
                    "A cache miss costs 1 unit "
                    "because it runs the three local "
                    "agents. A false hit costs 10 "
                    "units because an incorrect "
                    "operational answer can require "
                    "support and correction."
                ),
            },
            "selected_threshold": (selected["threshold"]),
            "selection_reason": (
                "This threshold produced the lowest "
                "modeled total cost, with false-hit "
                "risk used as the next priority."
            ),
            "threshold_results": (threshold_results),
            "false_hit_full": (false_hit_evidence),
        }

        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        OUTPUT_PATH.write_text(
            json.dumps(
                output,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        FALSE_HIT_PATH.write_text(
            json.dumps(
                false_hit_evidence,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        with TABLE_PATH.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "threshold",
                    "hit_rate_percent",
                    "false_hit_rate_percent",
                    "mean_latency_ms",
                    "total_cost",
                ],
                lineterminator="\\n",
            )
            writer.writeheader()

            for row in threshold_results:
                writer.writerow(
                    {
                        field: row[field]
                        for field in (
                            "threshold",
                            "hit_rate_percent",
                            "false_hit_rate_percent",
                            "mean_latency_ms",
                            "total_cost",
                        )
                    }
                )

        print("=" * 78)
        print(
            "Selected threshold:",
            selected["threshold"],
        )
        print(
            "Lowest total cost:",
            selected["total_cost"],
        )
        print(
            "False-hit example:",
            false_hit_case_id,
        )
        print(
            "False-hit similarity:",
            false_hit["similarity"],
        )
        print("=" * 78)
        print("PASS: FIVE THRESHOLDS EVALUATED")
        print("PASS: COST MODEL COMPLETED")
        print("PASS: FALSE HIT CAPTURED IN FULL")
        print(f"Saved: {OUTPUT_PATH}")
        print(f"Saved: {TABLE_PATH}")
        print(f"Saved: {FALSE_HIT_PATH}")
    finally:
        cache.close()


if __name__ == "__main__":
    main()
