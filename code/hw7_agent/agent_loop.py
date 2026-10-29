"""Handwritten bounded tool-using agent for DATA 260 HW7."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from hw5_mcp.safe_dispatcher import execute_tool

from src.model_client import ModelClient

DEFAULT_MODEL = "qwen3:8b"
DEFAULT_MAX_ITERATIONS = 7
DEFAULT_LOG_PATH = Path("reports/hw07/raw/part2_agent_runs.jsonl")

APPROVED_TOOLS = {
    "search_incidents",
    "incident_detail",
    "aggregate_incidents",
}

FAILURE_TYPES = {
    "malformed_arguments",
    "unknown_tool",
    "text_when_tool_required",
    "lost_multi_step_chain",
}


class CompletionModel(Protocol):
    """Interface shared by Ollama and offline test models."""

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float | None = None,
        json_format: bool = False,
    ) -> dict[str, Any]:
        """Return one model completion."""


def timestamp() -> str:
    """Return a timezone-aware timestamp."""

    return datetime.now(UTC).isoformat()


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract one JSON object from model output."""

    cleaned = text.strip()
    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        value = json.loads(cleaned)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start >= 0 and end > start:
        try:
            value = json.loads(cleaned[start : end + 1])
            if isinstance(value, dict):
                return value
        except json.JSONDecodeError:
            pass

    return {}


def tool_instructions() -> str:
    """Return the exact JSON action contract for the agent."""

    return """
You are a municipal-transit verification agent.

Use only these read-only tools:

1. search_incidents
   {"query": "non-empty text", "limit": integer from 1 through 50}

2. incident_detail
   {"incident_id": positive integer}

3. aggregate_incidents
   {"group_by": "category"} or {"group_by": "agency"}

Return exactly one JSON object at every model step.

Tool request:
{
  "action": "tool",
  "name": "tool name",
  "inputs": {}
}

Final response:
{
  "action": "final",
  "answer": "answer grounded only in tool observations"
}

Complete every step requested by the user before returning a final answer.
When a task requests multiple tool calls, do not stop after the first call.
Use identifiers and values only from tool observations.
Never invent an incident, identifier, count, category, route, or agency.
If a tool reports an error, explain it or correct the request safely.
""".strip()


def validate_tool_inputs(
    name: str,
    inputs: Any,
) -> str | None:
    """Return a specific validation error or None."""

    if not isinstance(inputs, dict):
        return "Tool inputs must be a JSON object."

    if name == "search_incidents":
        query = inputs.get("query")
        limit = inputs.get("limit", 10)

        if not isinstance(query, str) or not query.strip():
            return "search_incidents.query must be non-empty text."

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
            or limit > 50
        ):
            return "search_incidents.limit must be an integer from 1 through 50."

        unexpected = set(inputs) - {"query", "limit"}
        if unexpected:
            return f"search_incidents received unexpected inputs: {sorted(unexpected)}."

        return None

    if name == "incident_detail":
        incident_id = inputs.get("incident_id")

        if (
            isinstance(incident_id, bool)
            or not isinstance(incident_id, int)
            or incident_id < 1
        ):
            return "incident_detail.incident_id must be a positive integer."

        unexpected = set(inputs) - {"incident_id"}
        if unexpected:
            return f"incident_detail received unexpected inputs: {sorted(unexpected)}."

        return None

    if name == "aggregate_incidents":
        group_by = inputs.get("group_by")

        if group_by not in {"category", "agency"}:
            return "aggregate_incidents.group_by must be 'category' or 'agency'."

        unexpected = set(inputs) - {"group_by"}
        if unexpected:
            return (
                f"aggregate_incidents received unexpected inputs: {sorted(unexpected)}."
            )

        return None

    return f"Unknown or disallowed tool: {name}"


def append_jsonl(
    path: Path,
    record: dict[str, Any],
) -> None:
    """Append one machine-readable run record."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as file:
        file.write(
            json.dumps(
                record,
                sort_keys=True,
                default=str,
            )
        )
        file.write("\n")


def run_agent(
    user_input: str,
    *,
    model_client: CompletionModel | None = None,
    max_iterations: int = DEFAULT_MAX_ITERATIONS,
    log_path: str | Path = DEFAULT_LOG_PATH,
    tool_executor: Any = execute_tool,
) -> dict[str, Any]:
    """
    Run a bounded model-tool loop with one repair opportunity.

    Actual tool observations are appended as tool-role messages.
    """

    if not isinstance(user_input, str) or not user_input.strip():
        raise ValueError("user_input must be non-empty text")

    if not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations must be positive")

    client = (
        model_client
        if model_client is not None
        else ModelClient(
            model=DEFAULT_MODEL,
            temperature=0.0,
            num_ctx=4096,
        )
    )

    run_id = str(uuid.uuid4())
    started_at = timestamp()
    trace: list[dict[str, Any]] = []
    failures: list[str] = []
    repair_used = False
    total_tool_calls = 0
    total_input_tokens = 0
    total_output_tokens = 0
    total_latency_ms = 0.0

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": tool_instructions(),
        },
        {
            "role": "user",
            "content": user_input.strip(),
        },
    ]

    status = "iteration_ceiling"
    answer = (
        "The agent stopped at the hard iteration ceiling "
        "before producing a final answer."
    )

    for iteration in range(1, max_iterations + 1):
        try:
            response = client.complete(
                messages,
                temperature=0.0,
                json_format=True,
            )
        except Exception as exc:
            status = "model_error"
            answer = f"Model request failed safely: {exc}"
            break

        content = str(response.get("content", "")).strip()
        total_input_tokens += int(response.get("input_tokens", 0))
        total_output_tokens += int(response.get("output_tokens", 0))
        total_latency_ms += float(response.get("latency_ms", 0.0))

        decision = extract_json_object(content)
        action = decision.get("action")

        step: dict[str, Any] = {
            "iteration": iteration,
            "model_content": content,
            "action": action,
        }

        if action == "final":
            final_answer = decision.get("answer")

            if not isinstance(final_answer, str) or not final_answer.strip():
                problem = "Final answer must be non-empty text."
                failure_type = "text_when_tool_required"
            else:
                step["answer"] = final_answer.strip()
                trace.append(step)
                status = "completed"
                answer = final_answer.strip()
                break

        elif action == "tool":
            name = decision.get("name")
            inputs = decision.get("inputs")

            if not isinstance(name, str) or name not in APPROVED_TOOLS:
                problem = (
                    f"Unknown or disallowed tool. Use only {sorted(APPROVED_TOOLS)}."
                )
                failure_type = "unknown_tool"
            else:
                validation_error = validate_tool_inputs(name, inputs)

                if validation_error is not None:
                    problem = validation_error
                    failure_type = "malformed_arguments"
                else:
                    tool_output = tool_executor(name, inputs)
                    total_tool_calls += 1

                    step.update(
                        {
                            "tool_name": name,
                            "tool_inputs": inputs,
                            "tool_output": tool_output,
                        }
                    )
                    trace.append(step)

                    messages.append(
                        {
                            "role": "assistant",
                            "content": content,
                        }
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_name": name,
                            "content": tool_output,
                        }
                    )
                    continue

        else:
            problem = (
                "A tool call or final JSON object was required, "
                "but the response did not follow the action schema."
            )
            failure_type = "text_when_tool_required"

        failures.append(failure_type)
        step["validation_error"] = problem
        trace.append(step)

        if repair_used:
            status = "repair_failed"
            answer = f"The agent stopped cleanly after one failed repair: {problem}"
            break

        repair_used = True
        messages.append(
            {
                "role": "assistant",
                "content": content,
            }
        )
        messages.append(
            {
                "role": "user",
                "content": (
                    "Your previous response was invalid. "
                    f"Specific problem: {problem} "
                    "Repair it once and return only the required "
                    "JSON object."
                ),
            }
        )

    finished_at = timestamp()

    result = {
        "run_id": run_id,
        "user_input": user_input,
        "ok": status == "completed",
        "status": status,
        "answer": answer,
        "iterations": len(trace),
        "total_tool_calls": total_tool_calls,
        "repair_used": repair_used,
        "failures": failures,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "total_tokens": (total_input_tokens + total_output_tokens),
        "total_latency_ms": round(total_latency_ms, 2),
        "trace": trace,
        "started_at": started_at,
        "finished_at": finished_at,
    }

    append_jsonl(Path(log_path), result)
    return result
