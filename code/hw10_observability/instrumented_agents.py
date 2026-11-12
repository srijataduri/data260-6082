"""Instrumented Planner, Writer, and Reviewer agents."""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from typing import Any

from hw8_kafka.agent_runtime import run_agent
from hw8_kafka.ollama_client import ask_ollama

from hw10_observability.config import (
    DRAFTS_TOPIC,
    FINAL_TOPIC,
    INBOX_TOPIC,
    PLANNER_GROUP,
    REVIEWER_GROUP,
    TASKS_TOPIC,
    WRITER_GROUP,
)
from hw10_observability.trace_store import (
    SpanTimer,
    TraceSpan,
    TraceStore,
    utc_now,
)


def _required_text(
    payload: dict[str, Any],
    field: str,
) -> str:
    """Return one required nonempty string."""

    value = payload.get(field)

    if not isinstance(value, str):
        raise ValueError(f"Missing {field}")

    cleaned = value.strip()

    if not cleaned:
        raise ValueError(f"Missing {field}")

    return cleaned


def _trace_id(
    payload: dict[str, Any],
) -> str:
    """Use correlation_id as the trace ID."""

    return _required_text(
        payload,
        "correlation_id",
    )


def _record_queue_wait(
    store: TraceStore,
    payload: dict[str, Any],
    stage: str,
) -> None:
    """Record time waiting on one Kafka topic."""

    trace_id = _trace_id(payload)
    end_time = utc_now()
    emitted_at = payload.get("_emitted_at")

    metadata: dict[str, Any] = {
        "topic_stage": stage,
    }

    if not isinstance(emitted_at, str):
        emitted_at = end_time
        metadata["source_timestamp_missing"] = True

    try:
        started = datetime.fromisoformat(emitted_at)
        ended = datetime.fromisoformat(end_time)
        duration_ms = max(
            0.0,
            (ended - started).total_seconds() * 1000.0,
        )
    except ValueError:
        emitted_at = end_time
        duration_ms = 0.0
        metadata["source_timestamp_invalid"] = True

    store.write(
        TraceSpan(
            trace_id=trace_id,
            stage=stage,
            start_time=emitted_at,
            end_time=end_time,
            duration_ms=round(
                duration_ms,
                3,
            ),
            status="ok",
            metadata=metadata,
        )
    )


def _controlled_failure(
    payload: dict[str, Any],
    stage: str,
) -> None:
    """Raise a deterministic requested failure."""

    requested_stage = payload.get("force_error_stage")

    if requested_stage == stage:
        raise RuntimeError(f"Controlled HW10 failure at {stage}")


def process_inbox(
    payload: dict[str, Any],
    *,
    store: TraceStore | None = None,
) -> dict[str, Any]:
    """Create a plan and record inbox/planner spans."""

    trace_store = store or TraceStore()
    trace_id = _trace_id(payload)

    _record_queue_wait(
        trace_store,
        payload,
        "inbox",
    )

    with SpanTimer(
        trace_store,
        trace_id,
        "planner",
        metadata={
            "agent": "planner",
            "model": "qwen3:8b",
        },
    ):
        _controlled_failure(
            payload,
            "planner",
        )
        question = _required_text(
            payload,
            "question",
        )

        plan = ask_ollama(
            (
                "You are the planner for a "
                "municipal transit incident "
                "assistant. Create a short "
                "factual plan for another "
                "agent. Do not answer the "
                "question. Return only a "
                "numbered plan with at most "
                "three steps."
            ),
            question,
        )

    return {
        "correlation_id": trace_id,
        "question": question,
        "plan": plan,
        "status": "planned",
        "force_error_stage": payload.get("force_error_stage"),
        "_emitted_at": utc_now(),
    }


def process_task(
    payload: dict[str, Any],
    *,
    store: TraceStore | None = None,
) -> dict[str, Any]:
    """Create a draft and record tasks/writer spans."""

    trace_store = store or TraceStore()
    trace_id = _trace_id(payload)

    _record_queue_wait(
        trace_store,
        payload,
        "tasks",
    )

    with SpanTimer(
        trace_store,
        trace_id,
        "writer",
        metadata={
            "agent": "writer",
            "model": "qwen3:8b",
        },
    ):
        _controlled_failure(
            payload,
            "writer",
        )
        question = _required_text(
            payload,
            "question",
        )
        plan = _required_text(
            payload,
            "plan",
        )

        draft = ask_ollama(
            (
                "You are the writer for a "
                "municipal transit incident "
                "assistant. Answer the question "
                "using the supplied plan. Give "
                "a concise and practical answer "
                "of no more than four sentences."
            ),
            (f"Question:\n{question}\n\nPlan:\n{plan}"),
        )

    return {
        "correlation_id": trace_id,
        "question": question,
        "plan": plan,
        "draft": draft,
        "status": "drafted",
        "force_error_stage": payload.get("force_error_stage"),
        "_emitted_at": utc_now(),
    }


def process_draft(
    payload: dict[str, Any],
    *,
    store: TraceStore | None = None,
) -> dict[str, Any]:
    """Create final answer and record draft/reviewer spans."""

    trace_store = store or TraceStore()
    trace_id = _trace_id(payload)

    _record_queue_wait(
        trace_store,
        payload,
        "drafts",
    )

    with SpanTimer(
        trace_store,
        trace_id,
        "reviewer",
        metadata={
            "agent": "reviewer",
            "model": "qwen3:8b",
        },
    ):
        _controlled_failure(
            payload,
            "reviewer",
        )
        question = _required_text(
            payload,
            "question",
        )
        plan = _required_text(
            payload,
            "plan",
        )
        draft = _required_text(
            payload,
            "draft",
        )

        answer = ask_ollama(
            (
                "You are the reviewer for a "
                "municipal transit incident "
                "assistant. Check the draft for "
                "clarity, safety, relevance, "
                "and unsupported claims. Return "
                "only the corrected final answer "
                "in no more than four sentences."
            ),
            (f"Question:\n{question}\n\nDraft:\n{draft}"),
        )

    return {
        "correlation_id": trace_id,
        "question": question,
        "plan": plan,
        "draft": draft,
        "answer": answer,
        "status": "approved",
        "review": ("Checked for clarity, safety, relevance, and unsupported claims."),
        "_emitted_at": utc_now(),
    }


async def run_role(
    role: str,
) -> None:
    """Run one instrumented agent role."""

    if role == "planner":
        await run_agent(
            agent_name="HW10-PLANNER",
            input_topic=INBOX_TOPIC,
            output_topic=TASKS_TOPIC,
            group_id=PLANNER_GROUP,
            processor=process_inbox,
        )
        return

    if role == "writer":
        await run_agent(
            agent_name="HW10-WRITER",
            input_topic=TASKS_TOPIC,
            output_topic=DRAFTS_TOPIC,
            group_id=WRITER_GROUP,
            processor=process_task,
        )
        return

    if role == "reviewer":
        await run_agent(
            agent_name="HW10-REVIEWER",
            input_topic=DRAFTS_TOPIC,
            output_topic=FINAL_TOPIC,
            group_id=REVIEWER_GROUP,
            processor=process_draft,
        )
        return

    raise ValueError(f"Unsupported role: {role}")


def main() -> None:
    """Parse role and start one agent."""

    parser = argparse.ArgumentParser(description=("Run one instrumented HW10 agent"))
    parser.add_argument(
        "role",
        choices=(
            "planner",
            "writer",
            "reviewer",
        ),
    )
    arguments = parser.parse_args()

    asyncio.run(run_role(arguments.role))


if __name__ == "__main__":
    main()
