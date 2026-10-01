"""Offline assert-based tests for the HW5 safe dispatcher."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from hw5_mcp.safe_dispatcher import execute_tool


def success(data: dict[str, Any]) -> dict[str, Any]:
    """Create a mock successful domain response."""

    return {
        "ok": True,
        "data": data,
        "error": None,
    }


def failure(message: str) -> dict[str, Any]:
    """Create a mock rejected domain response."""

    return {
        "ok": False,
        "data": {},
        "error": message,
    }


def mock_search_incidents(
    query: str,
    limit: int = 10,
) -> dict[str, Any]:
    """Offline replacement for incident search."""

    if not query.strip():
        return failure("query must not be empty")

    if limit < 1 or limit > 50:
        return failure("limit must be between 1 and 50")

    return success(
        {
            "query": query,
            "count": 1,
            "incidents": [
                {
                    "id": 9,
                    "incident_code": "INC-000009",
                }
            ],
        }
    )


def mock_incident_detail(
    incident_id: int,
) -> dict[str, Any]:
    """Offline replacement for incident detail."""

    if incident_id < 1:
        return failure(
            "incident_id must be a positive integer"
        )

    return success(
        {
            "id": incident_id,
            "incident_code": "INC-000001",
        }
    )


def mock_aggregate_incidents(
    group_by: str = "category",
) -> dict[str, Any]:
    """Offline replacement for incident aggregation."""

    if group_by not in {
        "category",
        "agency",
    }:
        return failure(
            "group_by must be either "
            "'category' or 'agency'"
        )

    return success(
        {
            "group_by": group_by,
            "total_incidents": 5000,
        }
    )


MOCK_REGISTRY = {
    "search_incidents": mock_search_incidents,
    "incident_detail": mock_incident_detail,
    "aggregate_incidents": mock_aggregate_incidents,
}


def dispatch(
    name: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    """Call the dispatcher with injected offline tools."""

    return json.loads(
        execute_tool(
            name,
            inputs,
            tool_registry=MOCK_REGISTRY,
        )
    )


def test_valid_search() -> None:
    result = dispatch(
        "search_incidents",
        {
            "query": "Service Delay",
            "limit": 2,
        },
    )

    assert result["ok"] is True
    assert result["data"]["count"] == 1


def test_invalid_search() -> None:
    result = dispatch(
        "search_incidents",
        {
            "query": "Service Delay",
            "limit": 0,
        },
    )

    assert result["ok"] is False
    assert result["data"] == {}
    assert result["error"] == (
        "limit must be between 1 and 50"
    )


def test_valid_detail() -> None:
    result = dispatch(
        "incident_detail",
        {
            "incident_id": 1,
        },
    )

    assert result["ok"] is True
    assert result["data"]["incident_code"] == (
        "INC-000001"
    )


def test_invalid_detail() -> None:
    result = dispatch(
        "incident_detail",
        {
            "incident_id": -1,
        },
    )

    assert result["ok"] is False
    assert result["error"] == (
        "incident_id must be a positive integer"
    )


def test_valid_aggregate() -> None:
    result = dispatch(
        "aggregate_incidents",
        {
            "group_by": "category",
        },
    )

    assert result["ok"] is True
    assert result["data"]["total_incidents"] == 5000


def test_invalid_aggregate() -> None:
    result = dispatch(
        "aggregate_incidents",
        {
            "group_by": "route",
        },
    )

    assert result["ok"] is False
    assert result["error"] == (
        "group_by must be either "
        "'category' or 'agency'"
    )


def test_unknown_tool_blocked() -> None:
    result = dispatch(
        "delete_all_incidents",
        {},
    )

    assert result["ok"] is False
    assert "Unknown or disallowed tool" in result["error"]


def test_missing_required_input() -> None:
    result = dispatch(
        "incident_detail",
        {},
    )

    assert result["ok"] is False
    assert "Invalid inputs" in result["error"]


def test_tool_exception_is_caught() -> None:
    def crashing_tool() -> dict[str, Any]:
        raise RuntimeError("simulated offline crash")

    result = json.loads(
        execute_tool(
            "incident_detail",
            {},
            tool_registry={
                "incident_detail": crashing_tool,
            },
        )
    )

    assert result["ok"] is False
    assert result["data"] == {}
    assert "failed safely" in result["error"]


TESTS: list[
    tuple[str, Callable[[], None]]
] = [
    (
        "valid incident search",
        test_valid_search,
    ),
    (
        "invalid incident search",
        test_invalid_search,
    ),
    (
        "valid incident detail",
        test_valid_detail,
    ),
    (
        "invalid incident detail",
        test_invalid_detail,
    ),
    (
        "valid incident aggregation",
        test_valid_aggregate,
    ),
    (
        "invalid incident aggregation",
        test_invalid_aggregate,
    ),
    (
        "unknown tool is blocked",
        test_unknown_tool_blocked,
    ),
    (
        "missing required input",
        test_missing_required_input,
    ),
    (
        "tool exception is caught",
        test_tool_exception_is_caught,
    ),
]


def main() -> None:
    """Run all offline tests and print a final summary."""

    passed = 0

    for number, (name, test) in enumerate(
        TESTS,
        start=1,
    ):
        try:
            test()
            passed += 1
            print(
                f"PASS {number}: {name}"
            )
        except Exception as exc:
            print(
                f"FAIL {number}: {name}: {exc}"
            )

    total = len(TESTS)

    print()
    print(f"FINAL SUMMARY: {passed}/{total} tests passed")

    if passed != total:
        raise SystemExit(1)

    print(
        "PASS: Safe dispatcher offline verification "
        "succeeded."
    )


if __name__ == "__main__":
    main()