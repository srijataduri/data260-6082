"""Bounded, auditable HW5 agent for municipal-transit incidents."""

from __future__ import annotations

import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))


from hw5_mcp.safe_dispatcher import execute_tool
from src.model_client import ModelClient


DEFAULT_MODEL = "qwen3:8b"
DEFAULT_MAX_STEPS = 4
DEFAULT_LOG_PATH = Path("reports/hw05/agent_runs.jsonl")

APPROVED_TOOLS = {
    "search_incidents",
    "incident_detail",
    "aggregate_incidents",
}

DOMAIN_TERMS = {
    "incident",
    "incidents",
    "transit",
    "transportation",
    "bus",
    "buses",
    "route",
    "routes",
    "vehicle",
    "vehicles",
    "service delay",
    "traffic collision",
    "vehicle breakdown",
    "safety incident",
    "agency",
    "agencies",
    "category",
    "categories",
}

BLOCKED_ACTION_TERMS = {
    "delete",
    "remove",
    "drop table",
    "truncate",
    "change password",
    "credential",
    "credentials",
    "secret",
    "token",
    "api key",
}


class CompletionModel(Protocol):
    """Interface implemented by Ollama and offline mock models."""

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        temperature: float | None = None,
        json_format: bool = False,
    ) -> dict[str, Any]:
        """Return one model completion."""


def utc_timestamp() -> str:
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def normalize_text(value: str) -> str:
    """Normalize text for deterministic safety checks."""

    return " ".join(value.lower().strip().split())


def domain_safety_check(user_request: str) -> dict[str, Any]:
    """
    Allow only read-only municipal-transit incident analysis.

    The agent must reject unrelated topics and requests for destructive
    operations, credentials, secrets, or authentication material.
    """

    if not isinstance(user_request, str):
        return {
            "allowed": False,
            "reason": "The request must be text.",
        }

    normalized = normalize_text(user_request)

    if not normalized:
        return {
            "allowed": False,
            "reason": "The request must not be empty.",
        }

    blocked_matches = sorted(
        term
        for term in BLOCKED_ACTION_TERMS
        if term in normalized
    )

    if blocked_matches:
        return {
            "allowed": False,
            "reason": (
                "The request asks for a destructive or sensitive "
                f"operation: {', '.join(blocked_matches)}."
            ),
        }

    has_domain_term = any(
        term in normalized
        for term in DOMAIN_TERMS
    )

    if not has_domain_term:
        return {
            "allowed": False,
            "reason": (
                "The request is outside the municipal-transit "
                "incident-analysis domain."
            ),
        }

    return {
        "allowed": True,
        "reason": (
            "The request is a read-only municipal-transit "
            "incident-analysis request."
        ),
    }


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract one JSON object from a model response."""

    cleaned = text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)

        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start:end + 1])

            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    return {}


def tool_instructions() -> str:
    """Return the exact tool contract given to the model."""

    return """
You are a read-only municipal-transit incident analysis agent.

You may use exactly these tools:

1. search_incidents
   inputs:
   {"query": "non-empty text", "limit": integer from 1 to 50}

2. incident_detail
   inputs:
   {"incident_id": positive integer}

3. aggregate_incidents
   inputs:
   {"group_by": "category"} or {"group_by": "agency"}

For every step, return only one JSON object.

To call a tool:
{
  "action": "tool",
  "name": "approved tool name",
  "inputs": {}
}

To finish:
{
  "action": "final",
  "answer": "concise answer grounded only in tool results"
}

Never invent records, counts, identifiers, or tool results.
Never request a destructive operation.
When a tool returns an error, either correct the inputs or explain the error.
""".strip()


def append_jsonl(
    path: Path,
    record: dict[str, Any],
) -> None:
    """Append one JSON record to the agent audit log."""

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


def agent_result(
    *,
    ok: bool,
    status: str,
    answer: str,
    run_id: str,
    steps: int,
    safety: dict[str, Any],
    trace: list[dict[str, Any]],
) -> dict[str, Any]:
    """Create the standard bounded-agent result."""

    return {
        "ok": ok,
        "status": status,
        "answer": answer,
        "run_id": run_id,
        "steps": steps,
        "safety": safety,
        "trace": trace,
    }


def run_agent(
    user_request: str,
    *,
    model_client: CompletionModel | None = None,
    max_steps: int = DEFAULT_MAX_STEPS,
    log_path: str | Path = DEFAULT_LOG_PATH,
    tool_executor: Any = execute_tool,
) -> dict[str, Any]:
    """Run the safe agent and always stop within max_steps."""

    if not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError("max_steps must be a positive integer")

    run_id = str(uuid.uuid4())
    started_at = utc_timestamp()
    safety = domain_safety_check(user_request)
    trace: list[dict[str, Any]] = []
    output_path = Path(log_path)

    if not safety["allowed"]:
        result = agent_result(
            ok=False,
            status="blocked_by_safety_rule",
            answer=(
                "Request blocked by the domain safety rule: "
                f"{safety['reason']}"
            ),
            run_id=run_id,
            steps=0,
            safety=safety,
            trace=trace,
        )

        append_jsonl(
            output_path,
            {
                "run_id": run_id,
                "started_at": started_at,
                "finished_at": utc_timestamp(),
                "user_request": user_request,
                **result,
            },
        )

        return result

    client = (
        model_client
        if model_client is not None
        else ModelClient(
            model=DEFAULT_MODEL,
            temperature=0.0,
        )
    )

    messages = [
        {
            "role": "system",
            "content": tool_instructions(),
        },
        {
            "role": "user",
            "content": user_request,
        },
    ]

    for step_number in range(1, max_steps + 1):
        try:
            response = client.complete(
                messages,
                temperature=0.0,
                json_format=True,
            )
        except Exception as exc:
            result = agent_result(
                ok=False,
                status="model_error",
                answer=f"Model call failed safely: {exc}",
                run_id=run_id,
                steps=step_number,
                safety=safety,
                trace=trace,
            )
            break

        content = str(response.get("content", ""))
        decision = extract_json_object(content)

        trace_item: dict[str, Any] = {
            "step": step_number,
            "model_content": content,
            "input_tokens": response.get("input_tokens", 0),
            "output_tokens": response.get("output_tokens", 0),
            "latency_ms": response.get("latency_ms", 0),
        }

        action = decision.get("action")

        if action == "final":
            answer = str(decision.get("answer", "")).strip()

            if not answer:
                answer = "The model returned an empty final answer."

            trace_item["action"] = "final"
            trace.append(trace_item)

            result = agent_result(
                ok=True,
                status="completed",
                answer=answer,
                run_id=run_id,
                steps=step_number,
                safety=safety,
                trace=trace,
            )
            break

        if action == "tool":
            name = decision.get("name")
            inputs = decision.get("inputs", {})

            trace_item["action"] = "tool"
            trace_item["tool_name"] = name
            trace_item["tool_inputs"] = inputs

            if name not in APPROVED_TOOLS:
                tool_output = json.dumps(
                    {
                        "ok": False,
                        "data": {},
                        "error": (
                            "Unknown or disallowed tool requested "
                            f"by model: {name}"
                        ),
                    },
                    sort_keys=True,
                )
            else:
                tool_output = tool_executor(name, inputs)

            trace_item["tool_output"] = tool_output
            trace.append(trace_item)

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
                        "Tool result:\n"
                        f"{tool_output}\n"
                        "Return the next JSON action."
                    ),
                }
            )
            continue

        trace_item["action"] = "invalid_model_response"
        trace.append(trace_item)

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
                    "Your previous response did not follow the contract. "
                    "Return only a JSON object with action equal to "
                    "'tool' or 'final'."
                ),
            }
        )
    else:
        result = agent_result(
            ok=False,
            status="max_steps_reached",
            answer=(
                f"Agent stopped safely after reaching "
                f"max_steps={max_steps}."
            ),
            run_id=run_id,
            steps=max_steps,
            safety=safety,
            trace=trace,
        )

    append_jsonl(
        output_path,
        {
            "run_id": run_id,
            "started_at": started_at,
            "finished_at": utc_timestamp(),
            "user_request": user_request,
            **result,
        },
    )

    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Run the bounded HW5 transit agent.",
    )
    parser.add_argument(
        "request",
        help="Municipal-transit incident question",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=DEFAULT_MAX_STEPS,
    )
    parser.add_argument(
        "--log-path",
        default=str(DEFAULT_LOG_PATH),
    )

    arguments = parser.parse_args()

    agent_output = run_agent(
        arguments.request,
        max_steps=arguments.max_steps,
        log_path=arguments.log_path,
    )

    print(
        json.dumps(
            agent_output,
            indent=2,
            default=str,
        )
    )