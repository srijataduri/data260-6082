"""Run HW7 Part 2 verification, recovery, and reliability cases."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from hw7_agent.agent_loop import run_agent
from src.model_client import ModelClient

CASES_PATH = Path("reports/hw07/cases/part2_tasks.json")
AGENT_LOG_PATH = Path("reports/hw07/raw/part2_agent_runs.jsonl")
VERIFICATION_PATH = Path("reports/hw07/raw/part2_verification_results.json")
ERROR_PATH = Path("reports/hw07/raw/part2_error_recovery.json")
RELIABILITY_PATH = Path("reports/hw07/raw/part2_reliability_results.json")
SUMMARY_PATH = Path("reports/hw07/raw/part2_reliability_summary.json")


def load_cases() -> list[dict[str, Any]]:
    """Load the three committed fixed tasks."""

    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def tool_names(result: dict[str, Any]) -> list[str]:
    """Return executed tool names in trace order."""

    return [str(step["tool_name"]) for step in result["trace"] if step.get("tool_name")]


def tool_inputs(result: dict[str, Any], name: str) -> list[dict[str, Any]]:
    """Return inputs for each invocation of one tool."""

    return [
        step["tool_inputs"] for step in result["trace"] if step.get("tool_name") == name
    ]


def verify_case(
    task_id: str,
    result: dict[str, Any],
) -> tuple[bool, str]:
    """Deterministically verify the required tool sequence."""

    names = tool_names(result)

    if result["status"] != "completed":
        return False, f"Agent status was {result['status']}."

    if task_id == "A":
        if len(names) < 2:
            return False, "Task A required at least two tool calls."

        if names[0] != "search_incidents":
            return False, "Task A did not begin with search_incidents."

        if "incident_detail" not in names[1:]:
            return False, "Task A omitted incident_detail."

        return True, "Search followed by detail lookup."

    if task_id == "B":
        if len(names) < 2:
            return False, "Task B required at least two tool calls."

        if names[0] != "aggregate_incidents":
            return False, "Task B did not begin with aggregation."

        if "search_incidents" not in names[1:]:
            return False, "Task B omitted the supporting search."

        return True, "Aggregation followed by supporting search."

    if task_id == "C":
        if len(names) < 3:
            return False, "Task C required at least three tool calls."

        if names[0] != "search_incidents":
            return False, "Task C did not begin with a search."

        details = tool_inputs(result, "incident_detail")

        if len(details) < 2:
            return False, "Task C omitted one or both detail lookups."

        detail_ids = {item.get("incident_id") for item in details}

        if len(detail_ids) < 2:
            return False, "Task C did not use two different IDs."

        return True, "Search followed by two distinct detail lookups."

    return False, f"Unknown fixed task: {task_id}."


def classify_failure(
    result: dict[str, Any],
    verified: bool,
) -> str | None:
    """Classify an unsuccessful reliability attempt."""

    failures = result.get("failures", [])

    if failures:
        failure = str(failures[0])

        if failure in {
            "malformed_arguments",
            "unknown_tool",
            "text_when_tool_required",
        }:
            return failure

    if not verified:
        return "lost_multi_step_chain"

    return None


def compact_observation(tool_output: str) -> str:
    """Create a short observation suitable for terminal evidence."""

    try:
        envelope = json.loads(tool_output)
    except json.JSONDecodeError:
        return tool_output[:180]

    if not envelope.get("ok"):
        return f"ERROR: {envelope.get('error')}"

    data = envelope.get("data", {})

    if "incidents" in data:
        identifiers = [item.get("id") for item in data.get("incidents", [])[:3]]
        return f"count={data.get('count')} first_ids={identifiers}"

    if "groups" in data:
        groups = data.get("groups", [])
        first = groups[0] if groups else {}
        return (
            f"group_by={data.get('group_by')} "
            f"total={data.get('total_incidents')} "
            f"first_group={first}"
        )

    if "id" in data:
        agency = data.get("agency") or {}
        return (
            f"id={data.get('id')} "
            f"code={data.get('incident_code')} "
            f"route={data.get('route_number')} "
            f"category={data.get('category')} "
            f"agency={agency.get('agency_name')}"
        )

    return json.dumps(data, sort_keys=True)[:220]


def print_result(
    label: str,
    result: dict[str, Any],
    verified: bool | None = None,
    verification_note: str | None = None,
) -> None:
    """Print a concise labeled agent trace."""

    print(f"===== {label} =====")
    print(f"Status: {result['status']}")
    print(f"Tool calls: {result['total_tool_calls']}")
    print(f"Repair used: {result['repair_used']}")

    for step in result["trace"]:
        name = step.get("tool_name")

        if not name:
            continue

        print(f"  Step {step['iteration']}: {name} {step['tool_inputs']}")
        print(f"    Observation: {compact_observation(step['tool_output'])}")

    if verified is not None:
        print(f"Deterministic verification: {verified}")
        print(f"Verification note: {verification_note}")

    print(f"Final answer: {result['answer']}")
    print()


def run_verification(
    model: ModelClient,
) -> list[dict[str, Any]]:
    """Run the three required multi-step verification tasks."""

    saved: list[dict[str, Any]] = []

    print("HOMEWORK 7 PART 2: MULTI-STEP VERIFICATION")
    print("=" * 60)

    for case in load_cases():
        result = run_agent(
            case["prompt"],
            model_client=model,
            max_iterations=7,
            log_path=AGENT_LOG_PATH,
        )
        verified, note = verify_case(case["task_id"], result)

        record = {
            "task_id": case["task_id"],
            "name": case["name"],
            "prompt": case["prompt"],
            "verified": verified,
            "verification_note": note,
            "result": result,
        }
        saved.append(record)

        print_result(
            f"TASK {case['task_id']}: {case['name']}",
            result,
            verified,
            note,
        )

    VERIFICATION_PATH.write_text(
        json.dumps(saved, indent=2),
        encoding="utf-8",
    )

    passed = sum(item["verified"] for item in saved)
    print(f"Verified tasks: {passed}/3")
    print(f"Saved: {VERIFICATION_PATH}")

    return saved


def run_error_recovery(
    model: ModelClient,
) -> dict[str, Any]:
    """Request a nonexistent incident and verify clean handling."""

    prompt = (
        "Call incident_detail once for incident_id 999999. "
        "If the tool reports that the incident does not exist, "
        "return a concise final answer explaining the error. "
        "Do not substitute another incident ID."
    )

    result = run_agent(
        prompt,
        model_client=model,
        max_iterations=4,
        log_path=AGENT_LOG_PATH,
    )

    outputs = [str(step.get("tool_output", "")) for step in result["trace"]]

    handled = (
        result["status"] == "completed"
        and result["total_tool_calls"] == 1
        and any("not found" in output.lower() for output in outputs)
    )

    record = {
        "prompt": prompt,
        "handled_without_crash": handled,
        "result": result,
    }

    ERROR_PATH.write_text(
        json.dumps(record, indent=2),
        encoding="utf-8",
    )

    print("HOMEWORK 7 PART 2: ERROR RECOVERY")
    print("=" * 60)
    print_result("NONEXISTENT INCIDENT 999999", result)
    print(f"Handled without crash: {handled}")
    print(f"Saved: {ERROR_PATH}")

    return record


def run_reliability(
    model: ModelClient,
    attempts: int = 20,
) -> dict[str, Any]:
    """Run at least 20 fixed-case tool-use attempts."""

    cases = load_cases()
    records: list[dict[str, Any]] = []

    print("HOMEWORK 7 PART 2: RELIABILITY EXPERIMENT")
    print("=" * 60)
    print(f"Attempts: {attempts}")
    print("Model: qwen3:8b")
    print("Temperature: 0.0")
    print()

    for attempt in range(1, attempts + 1):
        case = cases[(attempt - 1) % len(cases)]

        result = run_agent(
            case["prompt"],
            model_client=model,
            max_iterations=7,
            log_path=AGENT_LOG_PATH,
        )

        verified, note = verify_case(case["task_id"], result)
        failure_type = classify_failure(result, verified)

        before_repair = verified and not result["repair_used"]
        after_repair = verified

        record = {
            "attempt": attempt,
            "task_id": case["task_id"],
            "task_name": case["name"],
            "well_formed_before_repair": before_repair,
            "well_formed_after_repair": after_repair,
            "verified": verified,
            "verification_note": note,
            "repair_used": result["repair_used"],
            "failure_type": failure_type,
            "status": result["status"],
            "tool_calls": result["total_tool_calls"],
            "tokens": result["total_tokens"],
            "latency_ms": result["total_latency_ms"],
            "run_id": result["run_id"],
            "trace": result["trace"],
            "answer": result["answer"],
        }
        records.append(record)

        print(
            f"Attempt {attempt:02d} "
            f"task={case['task_id']} "
            f"verified={verified} "
            f"repair={result['repair_used']} "
            f"failure={failure_type or 'none'}"
        )

    before_count = sum(item["well_formed_before_repair"] for item in records)
    after_count = sum(item["well_formed_after_repair"] for item in records)

    failure_counts = {
        name: sum(item["failure_type"] == name for item in records)
        for name in (
            "malformed_arguments",
            "unknown_tool",
            "text_when_tool_required",
            "lost_multi_step_chain",
        )
    }

    summary = {
        "attempts": attempts,
        "model": "qwen3:8b",
        "temperature": 0.0,
        "think": False,
        "num_ctx": 4096,
        "well_formed_before_repair_count": before_count,
        "well_formed_before_repair_rate": round(
            before_count / attempts,
            4,
        ),
        "well_formed_after_repair_count": after_count,
        "well_formed_after_repair_rate": round(
            after_count / attempts,
            4,
        ),
        "failure_counts": failure_counts,
        "total_tool_calls": sum(item["tool_calls"] for item in records),
    }

    RELIABILITY_PATH.write_text(
        json.dumps(records, indent=2),
        encoding="utf-8",
    )
    SUMMARY_PATH.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print()
    print("===== RELIABILITY SUMMARY =====")
    print(
        "Well-formed before repair: "
        f"{before_count}/{attempts} "
        f"({summary['well_formed_before_repair_rate']:.1%})"
    )
    print(
        "Well-formed after repair:  "
        f"{after_count}/{attempts} "
        f"({summary['well_formed_after_repair_rate']:.1%})"
    )

    for name, count in failure_counts.items():
        print(f"{name}: {count}")

    print(f"Saved: {RELIABILITY_PATH}")
    print(f"Saved: {SUMMARY_PATH}")

    return {
        "records": records,
        "summary": summary,
    }


def main() -> None:
    """Run the selected Part 2 mode."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices={
            "verification",
            "error",
            "reliability",
            "all",
        },
    )
    parser.add_argument(
        "--attempts",
        type=int,
        default=20,
    )
    arguments = parser.parse_args()

    model = ModelClient(
        model="qwen3:8b",
        temperature=0.0,
        num_ctx=4096,
        think=False,
    )

    AGENT_LOG_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if arguments.mode in {"verification", "all"}:
        run_verification(model)

    if arguments.mode in {"error", "all"}:
        run_error_recovery(model)

    if arguments.mode in {"reliability", "all"}:
        run_reliability(model, arguments.attempts)


if __name__ == "__main__":
    main()
