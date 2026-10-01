"""Safe, allowlisted entry point for the three HW5 domain tools."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from hw5_mcp.s6082_rel_server import (
    aggregate_incidents,
    incident_detail,
    search_incidents,
)


ToolFunction = Callable[..., dict[str, Any]]
ToolRegistry = Mapping[str, ToolFunction]


DEFAULT_TOOL_REGISTRY: dict[str, ToolFunction] = {
    "search_incidents": search_incidents,
    "incident_detail": incident_detail,
    "aggregate_incidents": aggregate_incidents,
}


def error_envelope(message: str) -> dict[str, Any]:
    """Create the standard domain error envelope."""

    return {
        "ok": False,
        "data": {},
        "error": message,
    }


def normalize_result(result: Any) -> dict[str, Any]:
    """Require a tool result to use the standard response envelope."""

    if not isinstance(result, dict):
        return error_envelope(
            "Tool returned a non-object response"
        )

    if set(result) != {"ok", "data", "error"}:
        return error_envelope(
            "Tool returned an invalid response envelope"
        )

    if not isinstance(result["ok"], bool):
        return error_envelope(
            "Tool response field 'ok' must be boolean"
        )

    if not isinstance(result["data"], dict):
        return error_envelope(
            "Tool response field 'data' must be an object"
        )

    if (
        result["error"] is not None
        and not isinstance(result["error"], str)
    ):
        return error_envelope(
            "Tool response field 'error' must be "
            "a string or null"
        )

    return result


def execute_tool(
    name: str,
    inputs: dict[str, Any],
    *,
    tool_registry: ToolRegistry | None = None,
) -> str:
    """Execute one allowlisted domain tool and return a JSON string."""

    registry = (
        DEFAULT_TOOL_REGISTRY
        if tool_registry is None
        else tool_registry
    )

    if not isinstance(name, str) or not name.strip():
        result = error_envelope(
            "Tool name must be a non-empty string"
        )
        return json.dumps(result, sort_keys=True)

    normalized_name = name.strip()

    if normalized_name not in registry:
        result = error_envelope(
            f"Unknown or disallowed tool: {normalized_name}"
        )
        return json.dumps(result, sort_keys=True)

    if not isinstance(inputs, dict):
        result = error_envelope(
            "Tool inputs must be a JSON object"
        )
        return json.dumps(result, sort_keys=True)

    tool = registry[normalized_name]

    try:
        raw_result = tool(**inputs)
        result = normalize_result(raw_result)

    except TypeError as exc:
        result = error_envelope(
            f"Invalid inputs for {normalized_name}: {exc}"
        )

    except Exception as exc:
        result = error_envelope(
            f"Tool {normalized_name} failed safely: {exc}"
        )

    return json.dumps(
        result,
        sort_keys=True,
        default=str,
    )