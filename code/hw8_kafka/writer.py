"""Writer process for the HW8 Kafka agent pipeline."""

from __future__ import annotations

import asyncio
from typing import Any

from hw8_kafka.agent_runtime import run_agent
from hw8_kafka.config import (
    DRAFTS_TOPIC,
    PREFIX,
    TASKS_TOPIC,
)
from hw8_kafka.ollama_client import ask_ollama


def process_task(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Create a draft answer from one planned task."""

    correlation_id = payload.get("correlation_id")
    question = payload.get("question")
    plan = payload.get("plan")

    if not isinstance(correlation_id, str) or not correlation_id:
        raise ValueError("Missing correlation_id")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Missing question")

    if not isinstance(plan, str) or not plan.strip():
        raise ValueError("Missing plan")

    draft = ask_ollama(
        (
            "You are the writer for a municipal transit "
            "incident assistant. Answer the question using "
            "the supplied plan. Give a concise and practical "
            "answer of no more than four sentences."
        ),
        (f"Question:\n{question.strip()}\n\nPlan:\n{plan.strip()}"),
    )

    return {
        "correlation_id": correlation_id,
        "question": question.strip(),
        "plan": plan.strip(),
        "draft": draft,
        "status": "drafted",
    }


async def main() -> None:
    """Run the separate Writer process."""

    await run_agent(
        agent_name="WRITER",
        input_topic=TASKS_TOPIC,
        output_topic=DRAFTS_TOPIC,
        group_id=f"{PREFIX}_writer_group",
        processor=process_task,
    )


if __name__ == "__main__":
    asyncio.run(main())
