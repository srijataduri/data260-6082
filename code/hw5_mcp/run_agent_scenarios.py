"""Run four real Ollama scenarios for HW5 Part 5."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hw5_mcp.bounded_agent import run_agent
from src.model_client import ModelClient


LOG_PATH = Path("reports/hw05/agent_runs.jsonl")
RESULTS_PATH = Path(
    "reports/hw05/raw/part5_real_scenarios.json"
)

SCENARIOS = [
    {
        "name": "search_service_delays",
        "request": (
            "Search the municipal transit incidents for "
            "Service Delay and summarize two matching records."
        ),
    },
    {
        "name": "incident_detail",
        "request": (
            "Retrieve municipal transit incident ID 1 and "
            "summarize its route, category, and agency."
        ),
    },
    {
        "name": "aggregate_by_category",
        "request": (
            "Aggregate all municipal transit incidents by "
            "category and report the incident counts."
        ),
    },
    {
        "name": "aggregate_by_agency",
        "request": (
            "Aggregate all municipal transit incidents by "
            "agency and report the incident totals."
        ),
    },
]


def has_tool_call(result: dict[str, Any]) -> bool:
    """Return whether the agent trace contains a tool call."""

    return any(
        item.get("action") == "tool"
        for item in result.get("trace", [])
    )


def main() -> None:
    """Run and save the four required real scenarios."""

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Start Part 5 evidence with a clean four-run audit log.
    LOG_PATH.write_text("", encoding="utf-8")

    model = ModelClient(
        model="qwen3:8b",
        temperature=0.0,
        num_ctx=4096,
    )

    saved_results: list[dict[str, Any]] = []

    print("HW5 Part 5 — Real Ollama Agent Scenarios")
    print("Model: qwen3:8b")
    print("Maximum steps per scenario: 4")
    print()

    for number, scenario in enumerate(SCENARIOS, start=1):
        print(
            f"===== Scenario {number}: "
            f"{scenario['name']} ====="
        )
        print(f"Request: {scenario['request']}")

        result = run_agent(
            scenario["request"],
            model_client=model,
            max_steps=4,
            log_path=LOG_PATH,
        )

        scenario_result = {
            "scenario_number": number,
            "scenario_name": scenario["name"],
            "request": scenario["request"],
            "result": result,
        }
        saved_results.append(scenario_result)

        print(f"Status: {result['status']}")
        print(f"Steps: {result['steps']}")
        print(f"Tool called: {has_tool_call(result)}")
        print(f"Answer: {result['answer']}")
        print()

    RESULTS_PATH.write_text(
        json.dumps(
            saved_results,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    completed_count = sum(
        item["result"]["status"] == "completed"
        for item in saved_results
    )

    tool_call_count = sum(
        has_tool_call(item["result"])
        for item in saved_results
    )

    log_lines = [
        line
        for line in LOG_PATH.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    print("===== FINAL SUMMARY =====")
    print(
        f"Completed scenarios: "
        f"{completed_count}/{len(SCENARIOS)}"
    )
    print(
        f"Scenarios with tool calls: "
        f"{tool_call_count}/{len(SCENARIOS)}"
    )
    print(f"JSONL audit records: {len(log_lines)}")
    print(f"Audit log: {LOG_PATH}")
    print(f"Raw results: {RESULTS_PATH}")

    assert completed_count == len(SCENARIOS)
    assert tool_call_count == len(SCENARIOS)
    assert len(log_lines) == len(SCENARIOS)

    for line in log_lines:
        parsed = json.loads(line)
        assert parsed["run_id"]
        assert parsed["started_at"]
        assert parsed["finished_at"]
        assert parsed["trace"]

    print(
        "PASS: All four real Ollama scenarios completed "
        "with tool calls."
    )
    print(
        "PASS: All four scenarios were recorded in "
        "agent_runs.jsonl."
    )


if __name__ == "__main__":
    main()