"""Planner process for the HW8 Kafka agent pipeline."""

from __future__ import annotations

import asyncio
from typing import Any

from hw8_kafka.agent_runtime import run_agent
from hw8_kafka.config import (
    INBOX_TOPIC,
    PREFIX,
    TASKS_TOPIC,
)
from hw8_kafka.ollama_client import ask_ollama


def process_inbox(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Convert one submitted question into a plan."""

    correlation_id = payload.get("correlation_id")
    question = payload.get("question")

    if not isinstance(correlation_id, str) or not correlation_id:
        raise ValueError("Missing correlation_id")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Missing question")

    plan = ask_ollama(
        (
            "You are the planner for a municipal transit "
            "incident assistant. Create a short factual plan "
            "for another agent. Do not answer the question. "
            "Return only a numbered plan with at most three steps."
        ),
        question.strip(),
    )

    return {
        "correlation_id": correlation_id,
        "question": question.strip(),
        "plan": plan,
        "status": "planned",
    }


async def main() -> None:
    """Run the separate Planner process."""

    await run_agent(
        agent_name="PLANNER",
        input_topic=INBOX_TOPIC,
        output_topic=TASKS_TOPIC,
        group_id=f"{PREFIX}_planner_group",
        processor=process_inbox,
    )


if __name__ == "__main__":
    asyncio.run(main())
