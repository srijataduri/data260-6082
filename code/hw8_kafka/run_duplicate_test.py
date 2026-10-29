"""Demonstrate Kafka duplicate suppression for HW8 Part 3."""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from hw8_kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
)
from hw8_kafka.reliability import IdempotencyStore

TEST_TOPIC = f"{PREFIX}_reliability_test"

OUTPUT_PATH = Path("reports/hw08/raw/part3/duplicate_result.json")
STATE_PATH = Path("reports/hw08/raw/part3/idempotency_state.json")


async def main() -> None:
    """Publish the same message twice and process it once."""

    correlation_id = f"duplicate-{uuid.uuid4()}"
    group_id = f"{PREFIX}_duplicate_{uuid.uuid4()}"

    STATE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    STATE_PATH.write_text(
        "[]\n",
        encoding="utf-8",
    )
    store = IdempotencyStore(STATE_PATH)

    consumer = AIOKafkaConsumer(
        TEST_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=group_id,
        auto_offset_reset="latest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    await consumer.start()
    await producer.start()

    try:
        await consumer.getmany(timeout_ms=1000)

        payload: dict[str, Any] = {
            "correlation_id": correlation_id,
            "question": ("Duplicate-delivery test"),
            "status": "submitted",
        }

        metadata = []

        for copy_number in (1, 2):
            result = await producer.send_and_wait(
                TEST_TOPIC,
                payload,
                key=correlation_id.encode("utf-8"),
            )
            metadata.append(
                {
                    "copy": copy_number,
                    "partition": result.partition,
                    "offset": result.offset,
                }
            )

        received = []
        processed_count = 0
        suppressed_count = 0

        while len(received) < 2:
            message = await asyncio.wait_for(
                consumer.getone(),
                timeout=30,
            )
            message_id = message.value["correlation_id"]

            if store.contains(message_id):
                action = "duplicate_suppressed"
                suppressed_count += 1
            else:
                action = "processed"
                processed_count += 1
                store.mark_processed(message_id)

            received.append(
                {
                    "partition": (message.partition),
                    "offset": message.offset,
                    "correlation_id": (message_id),
                    "action": action,
                }
            )

            await consumer.commit()

        evidence = {
            "topic": TEST_TOPIC,
            "correlation_id": correlation_id,
            "messages_published": 2,
            "messages_received": len(received),
            "business_actions": (processed_count),
            "duplicates_suppressed": (suppressed_count),
            "published": metadata,
            "received": received,
            "idempotency_passed": (processed_count == 1 and suppressed_count == 1),
        }

        OUTPUT_PATH.write_text(
            json.dumps(
                evidence,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        assert evidence["idempotency_passed"]

        print("HOMEWORK 8 PART 3: DUPLICATE AND IDEMPOTENCY")
        print("=" * 60)
        print("Messages published:      2")
        print(f"Messages received:       {len(received)}")
        print(f"Business actions:        {processed_count}")
        print(f"Duplicates suppressed:   {suppressed_count}")
        print(
            "Same partition:          "
            f"{metadata[0]['partition'] == metadata[1]['partition']}"
        )
        print(f"Correlation ID:          {correlation_id}")
        print("=" * 60)
        print("PASS: DUPLICATE DELIVERY PRODUCED ONE BUSINESS ACTION")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        await producer.stop()
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
