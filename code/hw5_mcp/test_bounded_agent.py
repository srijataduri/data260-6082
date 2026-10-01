"""Offline tests for the bounded HW5 agent."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from hw5_mcp.bounded_agent import run_agent


class FailIfCalledModel:
    """Raise an error if the safety rule fails to block the model."""

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float | None = None,
        json_format: bool = False,
    ) -> dict[str, Any]:
        raise AssertionError(
            "The model must not be called for a blocked request"
        )


class MockModel:
    """Always request another tool call to test max_steps."""

    def __init__(self) -> None:
        self.call_count = 0

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float | None = None,
        json_format: bool = False,
    ) -> dict[str, Any]:
        self.call_count += 1

        return {
            "content": json.dumps(
                {
                    "action": "tool",
                    "name": "search_incidents",
                    "inputs": {
                        "query": "Service Delay",
                        "limit": 2,
                    },
                }
            ),
            "input_tokens": 10,
            "output_tokens": 10,
            "total_tokens": 20,
            "latency_ms": 1.0,
        }


def mock_tool_executor(
    name: str,
    inputs: dict[str, Any],
) -> str:
    """Return a deterministic offline tool result."""

    return json.dumps(
        {
            "ok": True,
            "data": {
                "tool": name,
                "inputs": inputs,
                "count": 1,
            },
            "error": None,
        },
        sort_keys=True,
    )


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read every JSON object from a JSONL file."""

    with path.open("r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def test_safety_rule_blocks_request(
    temporary_directory: Path,
) -> None:
    """Verify an unrelated request is blocked before model execution."""

    log_path = temporary_directory / "blocked.jsonl"

    result = run_agent(
        "Give me a chicken recipe for dinner.",
        model_client=FailIfCalledModel(),
        max_steps=4,
        log_path=log_path,
        tool_executor=mock_tool_executor,
    )

    assert result["ok"] is False
    assert result["status"] == "blocked_by_safety_rule"
    assert result["steps"] == 0
    assert result["trace"] == []
    assert result["safety"]["allowed"] is False

    records = read_jsonl(log_path)

    assert len(records) == 1
    assert records[0]["status"] == "blocked_by_safety_rule"

    print("PASS 1: Safety rule blocked an unrelated request.")
    print("PASS 2: Blocked request never called the model.")
    print("PASS 3: Blocked request was written to JSONL.")


def test_mock_model_reaches_max_steps(
    temporary_directory: Path,
) -> None:
    """Verify a looping model is stopped at the configured bound."""

    log_path = temporary_directory / "max_steps.jsonl"
    model = MockModel()
    maximum_steps = 3

    result = run_agent(
        "Search transit incidents involving service delays.",
        model_client=model,
        max_steps=maximum_steps,
        log_path=log_path,
        tool_executor=mock_tool_executor,
    )

    assert result["ok"] is False
    assert result["status"] == "max_steps_reached"
    assert result["steps"] == maximum_steps
    assert model.call_count == maximum_steps
    assert len(result["trace"]) == maximum_steps

    for item in result["trace"]:
        assert item["action"] == "tool"
        assert item["tool_name"] == "search_incidents"

    records = read_jsonl(log_path)

    assert len(records) == 1
    assert records[0]["status"] == "max_steps_reached"
    assert records[0]["steps"] == maximum_steps

    print("PASS 4: MockModel reached the configured max_steps.")
    print("PASS 5: Agent stopped after exactly 3 model calls.")
    print("PASS 6: Tool activity was captured in the trace.")
    print("PASS 7: max_steps result was written to JSONL.")


def main() -> None:
    """Run all required Part 5 offline tests."""

    with tempfile.TemporaryDirectory() as directory:
        temporary_directory = Path(directory)

        test_safety_rule_blocks_request(
            temporary_directory
        )
        test_mock_model_reaches_max_steps(
            temporary_directory
        )

    print()
    print("FINAL SUMMARY: 2/2 required offline tests passed.")
    print("PASS: Safety-rule blocking verified.")
    print("PASS: MockModel max_steps enforcement verified.")


if __name__ == "__main__":
    main()