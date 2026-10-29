"""Reviewer process for the HW8 Kafka agent pipeline."""

from __future__ import annotations

import asyncio
from typing import Any

from hw8_kafka.agent_runtime import run_agent
from hw8_kafka.config import (
    DRAFTS_TOPIC,
    FINAL_TOPIC,
    PREFIX,
)
from hw8_kafka.ollama_client import ask_ollama


def process_draft(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Review a draft and produce the final answer."""

    correlation_id = payload.get("correlation_id")
    question = payload.get("question")
    draft = payload.get("draft")

    if not isinstance(correlation_id, str) or not correlation_id:
        raise ValueError("Missing correlation_id")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Missing question")

    if not isinstance(draft, str) or not draft.strip():
        raise ValueError("Missing draft")

    answer = ask_ollama(
        (
            "You are the reviewer for a municipal transit "
            "incident assistant. Check the draft for clarity, "
            "safety, relevance, and unsupported claims. Return "
            "only the corrected final answer in no more than "
            "four sentences."
        ),
        (f"Question:\n{question.strip()}\n\nDraft:\n{draft.strip()}"),
    )

    return {
        "correlation_id": correlation_id,
        "status": "approved",
        "answer": answer,
        "review": ("Checked for clarity, safety, relevance, and unsupported claims."),
    }


async def main() -> None:
    """Run the separate Reviewer process."""

    await run_agent(
        agent_name="REVIEWER",
        input_topic=DRAFTS_TOPIC,
        output_topic=FINAL_TOPIC,
        group_id=f"{PREFIX}_reviewer_group",
        processor=process_draft,
    )


if __name__ == "__main__":
    asyncio.run(main())
