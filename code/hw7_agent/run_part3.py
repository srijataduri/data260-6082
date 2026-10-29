"""Run the HW7 original-versus-Reflexion comparison."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hw7_agent.agent_loop import run_agent
from hw7_agent.reflexion import (
    answer_support_check,
    run_reflexion,
)
from hw7_agent.run_part2 import load_cases, verify_case
from src.model_client import ModelClient

ORIGINAL_PATH = Path("reports/hw07/raw/part3_original_results.json")
REFLEXION_PATH = Path("reports/hw07/raw/part3_reflexion_results.json")
COMPARISON_PATH = Path("reports/hw07/raw/part3_comparison.json")
DEMONSTRATION_PATH = Path("reports/hw07/raw/part3_failed_then_retried.json")
REFLECTION_PATH = Path("reports/hw07/raw/part3_reflections.jsonl")
RUN_LOG_PATH = Path("reports/hw07/raw/part3_agent_runs.jsonl")


def save_json(
    path: Path,
    value: Any,
) -> None:
    """Save formatted machine-readable JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def run_original_tasks(
    model: ModelClient,
    cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Run the original Part 2 loop on all fixed tasks."""

    records: list[dict[str, Any]] = []

    print("ORIGINAL LOOP")
    print("-" * 68)

    for case in cases:
        result = run_agent(
            case["prompt"],
            model_client=model,
            max_iterations=7,
            log_path=RUN_LOG_PATH,
        )

        sequence_ok, verifier_note = verify_case(
            case["task_id"],
            result,
        )
        support_ok, support_note = answer_support_check(
            case["task_id"],
            result,
        )

        success = sequence_ok and support_ok

        record = {
            "task_id": case["task_id"],
            "task_name": case["name"],
            "success": success,
            "sequence_verified": sequence_ok,
            "answer_supported": support_ok,
            "verifier_note": verifier_note,
            "support_note": support_note,
            "result": result,
        }
        records.append(record)

        print(
            f"Task {case['task_id']}: "
            f"success={success} "
            f"tools={result['total_tool_calls']} "
            f"tokens={result['total_tokens']} "
            f"latency_ms={result['total_latency_ms']}"
        )

    print()
    return records


def run_reflexion_tasks(
    model: ModelClient,
    cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Run bounded Reflexion on all fixed tasks."""

    records: list[dict[str, Any]] = []

    print("REFLEXION LOOP")
    print("-" * 68)

    for case in cases:
        result = run_reflexion(
            case,
            model_client=model,
            max_retries=2,
            tool_budget=12,
            token_budget=12000,
            first_attempt_iterations=7,
            later_attempt_iterations=7,
            reflection_path=REFLECTION_PATH,
            run_log_path=RUN_LOG_PATH,
        )
        records.append(result)

        print(
            f"Task {case['task_id']}: "
            f"success={result['success']} "
            f"stop={result['stop_reason']} "
            f"retries={result['retry_count']} "
            f"tools={result['tool_calls']} "
            f"tokens={result['tokens']} "
            f"latency_ms={result['latency_ms']}"
        )

    print()
    return records


def original_metrics(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate metrics for original-loop records."""

    false_rejections = sum(
        not item["sequence_verified"] and item["answer_supported"] for item in records
    )

    return {
        "task_success_count": sum(item["success"] for item in records),
        "task_count": len(records),
        "unsupported_claims": sum(not item["answer_supported"] for item in records),
        "retry_count": 0,
        "retry_rate": 0.0,
        "tool_calls": sum(item["result"]["total_tool_calls"] for item in records),
        "tokens": sum(item["result"]["total_tokens"] for item in records),
        "latency_ms": round(
            sum(item["result"]["total_latency_ms"] for item in records),
            2,
        ),
        "verifier_false_rejections": false_rejections,
    }


def reflexion_metrics(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate metrics for Reflexion-loop records."""

    unsupported = 0
    false_rejections = 0

    for record in records:
        if not record["attempts"]:
            unsupported += 1
            continue

        final_attempt = record["attempts"][-1]

        if not final_attempt["answer_supported"]:
            unsupported += 1

        false_rejections += sum(
            not attempt["sequence_verified"] and attempt["answer_supported"]
            for attempt in record["attempts"]
        )

    retried_tasks = sum(record["retry_count"] > 0 for record in records)

    return {
        "task_success_count": sum(record["success"] for record in records),
        "task_count": len(records),
        "unsupported_claims": unsupported,
        "retry_count": sum(record["retry_count"] for record in records),
        "retry_rate": round(
            retried_tasks / len(records),
            4,
        ),
        "tool_calls": sum(record["tool_calls"] for record in records),
        "tokens": sum(record["tokens"] for record in records),
        "latency_ms": round(
            sum(record["latency_ms"] for record in records),
            2,
        ),
        "verifier_false_rejections": false_rejections,
    }


def print_comparison(
    original: dict[str, Any],
    reflexion: dict[str, Any],
) -> None:
    """Print a compact comparison table."""

    print("ORIGINAL VS. REFLEXION COMPARISON")
    print("=" * 72)
    print(f"{'Metric':<30}{'Original':>18}{'Reflexion':>18}")
    print("-" * 72)

    rows = [
        (
            "Task success",
            (f"{original['task_success_count']}/{original['task_count']}"),
            (f"{reflexion['task_success_count']}/{reflexion['task_count']}"),
        ),
        (
            "Unsupported claims",
            original["unsupported_claims"],
            reflexion["unsupported_claims"],
        ),
        (
            "Retry rate",
            f"{original['retry_rate']:.1%}",
            f"{reflexion['retry_rate']:.1%}",
        ),
        (
            "Tool calls",
            original["tool_calls"],
            reflexion["tool_calls"],
        ),
        (
            "Tokens",
            original["tokens"],
            reflexion["tokens"],
        ),
        (
            "Latency (ms)",
            f"{original['latency_ms']:.2f}",
            f"{reflexion['latency_ms']:.2f}",
        ),
        (
            "Verifier false rejections",
            original["verifier_false_rejections"],
            reflexion["verifier_false_rejections"],
        ),
    ]

    for label, original_value, reflexion_value in rows:
        print(f"{label:<30}{str(original_value):>18}{str(reflexion_value):>18}")

    print("=" * 72)
    print()


def run_failed_then_retried(
    model: ModelClient,
    task: dict[str, Any],
) -> dict[str, Any]:
    """Force a bounded first-attempt failure, then retry."""

    print("FAILED-THEN-RETRIED REFLEXION DEMONSTRATION")
    print("=" * 68)
    print("First attempt ceiling: 2 iterations (two tools, no final-answer iteration)")
    print("Retry ceiling: 7 iterations")

    result = run_reflexion(
        task,
        model_client=model,
        max_retries=2,
        tool_budget=8,
        token_budget=12000,
        first_attempt_iterations=2,
        later_attempt_iterations=7,
        reflection_path=REFLECTION_PATH,
        run_log_path=RUN_LOG_PATH,
    )

    print(f"Task: {result['task_id']}")
    print(f"Final success: {result['success']}")
    print(f"Stop reason: {result['stop_reason']}")
    print(f"Attempts: {result['attempt_count']}")
    print(f"Retries: {result['retry_count']}")
    print(f"Total tool calls: {result['tool_calls']}")

    for attempt in result["attempts"]:
        print(
            f"Attempt {attempt['attempt']}: "
            f"status={attempt['result']['status']} "
            f"success={attempt['success']} "
            f"verifier={attempt['verifier_note']}"
        )

    for reflection in result["reflections"]:
        print("Stored reflection:")
        print(
            "  Failure:",
            reflection["failure_explanation"],
        )
        print(
            "  Evidence status:",
            reflection["evidence"]["status"],
        )
        print(
            "  Revised strategy:",
            reflection["revised_strategy"],
        )

    print("=" * 68)
    print()

    return result


def main() -> None:
    """Run the complete Part 3 experiment."""

    REFLECTION_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REFLECTION_PATH.write_text("", encoding="utf-8")
    RUN_LOG_PATH.write_text("", encoding="utf-8")

    cases = load_cases()

    model = ModelClient(
        model="qwen3:8b",
        temperature=0.0,
        num_ctx=4096,
        think=False,
    )

    print("HOMEWORK 7 PART 3: BOUNDED REFLEXION")
    print("=" * 72)
    print("Model: qwen3:8b")
    print("Temperature: 0.0")
    print("Maximum Reflexion retries: 2")
    print()

    original_records = run_original_tasks(model, cases)
    reflexion_records = run_reflexion_tasks(model, cases)

    original_summary = original_metrics(original_records)
    reflexion_summary = reflexion_metrics(reflexion_records)

    comparison = {
        "configuration": {
            "model": "qwen3:8b",
            "temperature": 0.0,
            "think": False,
            "num_ctx": 4096,
            "max_reflexion_retries": 2,
            "tool_budget_per_task": 12,
            "token_budget_per_task": 12000,
        },
        "original": original_summary,
        "reflexion": reflexion_summary,
    }

    print_comparison(
        original_summary,
        reflexion_summary,
    )

    demonstration = run_failed_then_retried(
        model,
        cases[0],
    )

    save_json(ORIGINAL_PATH, original_records)
    save_json(REFLEXION_PATH, reflexion_records)
    save_json(COMPARISON_PATH, comparison)
    save_json(DEMONSTRATION_PATH, demonstration)

    print("SAVED PART 3 EVIDENCE")
    print("-" * 68)
    print(ORIGINAL_PATH)
    print(REFLEXION_PATH)
    print(COMPARISON_PATH)
    print(DEMONSTRATION_PATH)
    print(REFLECTION_PATH)

    assert len(original_records) == 3
    assert len(reflexion_records) == 3
    assert demonstration["success"]
    assert demonstration["retry_count"] >= 1
    assert demonstration["reflections"]

    print("PASS: Original and Reflexion loops compared on 3 tasks.")
    print("PASS: Failed-then-retried reflection was stored.")
    print("PASS: Retry, tool, and token budgets were bounded.")


if __name__ == "__main__":
    main()
