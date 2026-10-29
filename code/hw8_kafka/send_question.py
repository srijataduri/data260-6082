"""Submit one question and await the HW8 pipeline result."""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from hw8_kafka.config import (
    FINAL_TOPIC,
    INBOX_TOPIC,
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
)

OUTPUT_PATH = Path("reports/hw08/raw/part2/pipeline_result.json")

QUESTION = (
    "A municipal transit vehicle breaks down while carrying "
    "passengers. What should the dispatcher do first, and "
    "what information should be recorded?"
)


async def wait_for_result(
    consumer: AIOKafkaConsumer,
    correlation_id: str,
) -> dict[str, Any]:
    """Wait for the matching final message."""

    async for message in consumer:
        result = message.value

        if result.get("correlation_id") == correlation_id:
            return result

    raise RuntimeError("Final-result consumer stopped")


async def main() -> None:
    """Submit a question and save the final response."""

    correlation_id = str(uuid.uuid4())

    consumer = AIOKafkaConsumer(
        FINAL_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=f"{PREFIX}_demo_{correlation_id}",
        auto_offset_reset="latest",
        enable_auto_commit=True,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    await consumer.start()
    await producer.start()

    try:
        request = {
            "correlation_id": correlation_id,
            "question": QUESTION,
            "status": "submitted",
        }

        print("HOMEWORK 8 PART 2: AGENT PIPELINE")
        print("=" * 64)
        print(f"Correlation ID: {correlation_id}")
        print(f"Question: {QUESTION}")
        print()
        print(f"[CLIENT] Sending to {INBOX_TOPIC}")

        metadata = await producer.send_and_wait(
            INBOX_TOPIC,
            request,
            key=correlation_id.encode("utf-8"),
        )

        print(f"[CLIENT] SENT partition={metadata.partition} offset={metadata.offset}")
        print(f"[CLIENT] Waiting on {FINAL_TOPIC}")

        final_result = await asyncio.wait_for(
            wait_for_result(consumer, correlation_id),
            timeout=600,
        )

        evidence = {
            "student": "Srija Taduri",
            "sid4": 6082,
            "question": QUESTION,
            "correlation_id": correlation_id,
            "final_result": final_result,
            "correlation_id_preserved": (
                final_result.get("correlation_id") == correlation_id
            ),
        }

        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        OUTPUT_PATH.write_text(
            json.dumps(evidence, indent=2) + "\n",
            encoding="utf-8",
        )

        assert final_result["status"] == "approved"
        assert final_result["answer"]
        assert evidence["correlation_id_preserved"]

        print()
        print("FINAL RESULT")
        print("-" * 64)
        print(json.dumps(final_result, indent=2))
        print("-" * 64)
        print("PASS: FINAL STATUS AND ANSWER RETURNED")
        print("PASS: CORRELATION ID PRESERVED")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        await producer.stop()
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
