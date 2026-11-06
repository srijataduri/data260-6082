"""Run the complete HW9 Part 4 experiment."""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
import time
from pathlib import Path
from typing import Any

from hw9_cache.config import (
    SID4,
    STUDENT_NAME,
)
from hw9_cache.self_improving_agents import (
    LessonStore,
    ReferenceDataset,
    TwoAgentSystem,
)

DATA_DIR = Path("data/hw09")
OUTPUT_DIR = Path("reports/hw09/raw/part4")
RESULT_PATH = OUTPUT_DIR / "self_improvement_result.json"
TABLE_PATH = OUTPUT_DIR / "variant_results.csv"

VARIANTS = [
    {
        "name": "Baseline",
        "evaluator_repair": False,
        "use_lessons": False,
        "max_attempts": 1,
    },
    {
        "name": "Evaluator Repair",
        "evaluator_repair": True,
        "use_lessons": False,
        "max_attempts": 2,
    },
    {
        "name": "Lesson Memory",
        "evaluator_repair": False,
        "use_lessons": True,
        "max_attempts": 1,
    },
    {
        "name": "Validated Improvement",
        "evaluator_repair": True,
        "use_lessons": True,
        "max_attempts": 2,
    },
]


def load_items(
    filename: str,
) -> list[dict[str, Any]]:
    """Load input-only dataset items."""

    payload = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))

    return payload["items"]


def file_hash(
    path: Path,
) -> str:
    """Return a file SHA-256 digest."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_items(
    system: TwoAgentSystem,
    items: list[dict[str, Any]],
    *,
    evaluator_repair: bool,
    use_lessons: bool,
    max_attempts: int,
    controlled_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Run a list of inputs and record latency."""

    controlled_ids = controlled_ids or set()
    results: list[dict[str, Any]] = []

    for item in items:
        started_at = time.perf_counter()

        result = system.run(
            item,
            evaluator_repair=(evaluator_repair),
            use_lessons=use_lessons,
            controlled_failure=(item["id"] in controlled_ids),
            max_attempts=max_attempts,
        )

        result["latency_ms"] = round(
            (time.perf_counter() - started_at) * 1000,
            3,
        )
        results.append(result)

    return results


def summarize_variant(
    name: str,
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Summarize one final test variant."""

    correct = sum(result["passed"] for result in results)
    total = len(results)

    return {
        "variant": name,
        "correct_answers": correct,
        "incorrect_answers": (total - correct),
        "average_attempts": round(
            statistics.mean(result["attempt_count"] for result in results),
            3,
        ),
        "average_latency_ms": round(
            statistics.mean(result["latency_ms"] for result in results),
            3,
        ),
        "results": results,
    }


def passed_ids(
    results: list[dict[str, Any]],
) -> set[str]:
    """Return IDs that passed evaluation."""

    return {result["item_id"] for result in results if result["passed"]}


def main() -> None:
    """Run training, validation, and final tests."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    training_items = load_items("training_data.json")
    validation_items = load_items("validation_data.json")
    test_items = load_items("test_data.json")

    test_path = DATA_DIR / "test_data.json"
    test_hash_before = file_hash(test_path)

    reference = ReferenceDataset()
    lesson_store = LessonStore()
    lesson_store.clear()

    system = TwoAgentSystem(
        reference=reference,
        lesson_store=lesson_store,
    )

    print(f"Student: {STUDENT_NAME} | SID4: {SID4}")
    print("HOMEWORK 9 PART 4: SELF-IMPROVING AGENTS")
    print("=" * 76)

    training_results = run_items(
        system,
        training_items[:2],
        evaluator_repair=True,
        use_lessons=False,
        max_attempts=2,
        controlled_ids={
            "train_001",
            "train_002",
        },
    )

    controlled_revision = training_results[0]

    print(
        "Controlled failures revised:",
        len(training_results),
    )
    print(
        "Revision example final result:",
        controlled_revision["final_evaluation"]["result"],
    )

    validation_before = run_items(
        system,
        validation_items,
        evaluator_repair=False,
        use_lessons=False,
        max_attempts=1,
    )

    candidate_lesson = lesson_store.add(
        lesson_id="lesson_001",
        failure_pattern=(
            "Incident answers omit multiple "
            "operational details such as safety, "
            "location, affected people, response, "
            "or follow-up."
        ),
        correction=(
            "For incident questions, explicitly "
            "cover the relevant safety or affected "
            "people, exact location or time, incident "
            "details, response or notification, and "
            "follow-up action."
        ),
        applies_to_terms=[
            "details",
            "breaks down",
            "stalls",
            "hurt",
            "injury",
            "accessibility",
            "lift",
        ],
    )

    validation_after = run_items(
        system,
        validation_items,
        evaluator_repair=False,
        use_lessons=True,
        max_attempts=1,
    )

    before_passed = passed_ids(validation_before)
    after_passed = passed_ids(validation_after)

    no_regression = before_passed <= after_passed
    failure_cases_improved_or_same = len(after_passed) >= len(before_passed)

    lesson_revised = False

    if not (no_regression and failure_cases_improved_or_same):
        lesson_revised = True
        lesson_store.clear()

        candidate_lesson = lesson_store.add(
            lesson_id="lesson_001",
            failure_pattern=(
                "Safety-related incident answers omit operational response details."
            ),
            correction=(
                "For vehicle, injury, or "
                "accessibility incidents, "
                "include safety, location, "
                "affected people, response, "
                "and follow-up when relevant."
            ),
            applies_to_terms=[
                "breaks down",
                "stalls",
                "hurt",
                "injury",
                "accessibility",
                "lift",
            ],
        )

        validation_after = run_items(
            system,
            validation_items,
            evaluator_repair=False,
            use_lessons=True,
            max_attempts=1,
        )
        after_passed = passed_ids(validation_after)
        no_regression = before_passed <= after_passed
        failure_cases_improved_or_same = len(after_passed) >= len(before_passed)

    lesson_kept = no_regression and failure_cases_improved_or_same

    if not lesson_kept:
        lesson_store.clear()
        raise AssertionError("Candidate lesson failed validation")

    print(
        "Validation before:",
        f"{len(before_passed)}/{len(validation_items)}",
    )
    print(
        "Validation after: ",
        f"{len(after_passed)}/{len(validation_items)}",
    )
    print(
        "Previously correct retained:",
        no_regression,
    )
    print(
        "Lesson kept:",
        lesson_kept,
    )
    print(
        "Lesson revised:",
        lesson_revised,
    )
    print("=" * 76)

    variant_summaries: list[dict[str, Any]] = []

    for variant in VARIANTS:
        results = run_items(
            system,
            test_items,
            evaluator_repair=(variant["evaluator_repair"]),
            use_lessons=(variant["use_lessons"]),
            max_attempts=(variant["max_attempts"]),
        )

        summary = summarize_variant(
            variant["name"],
            results,
        )
        variant_summaries.append(summary)

        print(
            f"{variant['name']:<24} "
            f"correct="
            f"{summary['correct_answers']}/"
            f"{len(test_items)} "
            f"attempts="
            f"{summary['average_attempts']:.3f} "
            f"latency="
            f"{summary['average_latency_ms']:.3f} ms"
        )

    lesson_reuse_example = next(
        result
        for summary in variant_summaries
        if summary["variant"] == "Validated Improvement"
        for result in summary["results"]
        if (result["lessons_used"] and result["passed"])
    )

    final_lessons = lesson_store.load()
    test_hash_after = file_hash(test_path)

    validation_summary = {
        "before_correct": len(before_passed),
        "after_correct": len(after_passed),
        "total": len(validation_items),
        "failure_cases_improved_or_same": (failure_cases_improved_or_same),
        "previously_correct_remained_correct": (no_regression),
        "unrelated_questions_safe": (no_regression),
        "lesson_revised": lesson_revised,
        "lesson_kept": lesson_kept,
        "before_results": (validation_before),
        "after_results": (validation_after),
    }

    output = {
        "student": STUDENT_NAME,
        "sid4": SID4,
        "reference_records": 12,
        "maximum_attempts": 2,
        "controlled_revision": (controlled_revision),
        "training_results": (training_results),
        "candidate_lesson": (candidate_lesson),
        "validation": (validation_summary),
        "lesson_reuse_example": (lesson_reuse_example),
        "lessons": final_lessons,
        "test_dataset": {
            "items": len(test_items),
            "sha256_before": (test_hash_before),
            "sha256_after": (test_hash_after),
            "unchanged": (test_hash_before == test_hash_after),
        },
        "variants": (variant_summaries),
        "communication": (
            "The Answering Agent produces an "
            "answer. The Evaluator Agent compares "
            "it with reference facts and returns "
            "PASS or REVISE with feedback. A second "
            "answer is allowed only after REVISE."
        ),
        "lesson_reuse": (
            "Relevant saved lessons are loaded "
            "before answer generation and their "
            "use_count is incremented."
        ),
        "stopping_condition": (
            "The system stops after PASS or after the second answer attempt."
        ),
        "validation_process": (
            "The candidate lesson is kept only "
            "when validation failures improve or "
            "remain unchanged and previously "
            "correct answers remain correct."
        ),
        "limitation": (
            "Keyword-based ground-truth checking "
            "is reproducible but may miss valid "
            "synonyms or nuanced correctness."
        ),
    }

    RESULT_PATH.write_text(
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
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "variant",
                "correct_answers",
                "incorrect_answers",
                "average_attempts",
                "average_latency_ms",
            ],
            lineterminator="\n",
        )
        writer.writeheader()

        for summary in variant_summaries:
            writer.writerow(
                {
                    field: summary[field]
                    for field in (
                        "variant",
                        "correct_answers",
                        "incorrect_answers",
                        "average_attempts",
                        "average_latency_ms",
                    )
                }
            )

    assert controlled_revision["attempt_count"] == 2
    assert controlled_revision["attempts"][0]["evaluation"]["result"] == "REVISE"
    assert lesson_kept
    assert lesson_reuse_example["lessons_used"]
    assert test_hash_before == test_hash_after
    assert len(variant_summaries) == 4

    print("=" * 76)
    print(
        "Lesson reuse item:",
        lesson_reuse_example["item_id"],
    )
    print(
        "Lesson loaded:",
        lesson_reuse_example["lessons_used"],
    )
    print(
        "Test dataset unchanged:",
        test_hash_before == test_hash_after,
    )
    print("=" * 76)
    print("PASS: CONTROLLED REVISION COMPLETED")
    print("PASS: LESSON CREATED AND REUSED")
    print("PASS: LESSON VALIDATED BEFORE KEEPING")
    print("PASS: FOUR VARIANTS EVALUATED")
    print("PASS: HELD-OUT TEST DATA UNCHANGED")
    print(f"Saved: {RESULT_PATH}")
    print(f"Saved: {TABLE_PATH}")


if __name__ == "__main__":
    main()
