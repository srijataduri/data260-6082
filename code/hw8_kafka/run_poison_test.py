"""Test retries and dead-letter handling for HW8 Part 3."""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from hw8_kafka.config import (
    DEAD_LETTER_TOPIC,
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
)
from hw8_kafka.reliability import (
    make_dead_letter,
    retry_delay_seconds,
)

TEST_TOPIC = f"{PREFIX}_reliability_test"
MAX_ATTEMPTS = 3

OUTPUT_PATH = Path("reports/hw08/raw/part3/poison_result.json")


def validate_message(
    payload: dict[str, Any],
) -> None:
    """Reject a message without a usable question."""

    question = payload.get("question")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Missing question")


async def main() -> None:
    """Retry one poison message and send it to the DLQ."""

    correlation_id = f"poison-{uuid.uuid4()}"

    source_consumer = AIOKafkaConsumer(
        TEST_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=(f"{PREFIX}_poison_source_{uuid.uuid4()}"),
        auto_offset_reset="latest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    dlq_consumer = AIOKafkaConsumer(
        DEAD_LETTER_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=(f"{PREFIX}_poison_dlq_{uuid.uuid4()}"),
        auto_offset_reset="latest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    await source_consumer.start()
    await dlq_consumer.start()
    await producer.start()

    try:
        await source_consumer.getmany(timeout_ms=1000)
        await dlq_consumer.getmany(timeout_ms=1000)

        poison_payload = {
            "correlation_id": correlation_id,
            "question": "",
            "status": "submitted",
        }

        sent = await producer.send_and_wait(
            TEST_TOPIC,
            poison_payload,
            key=correlation_id.encode("utf-8"),
        )

        source_message = await asyncio.wait_for(
            source_consumer.getone(),
            timeout=30,
        )

        attempts = []
        final_error = ""

        for attempt in range(
            1,
            MAX_ATTEMPTS + 1,
        ):
            try:
                validate_message(source_message.value)
            except ValueError as error:
                final_error = str(error)
                attempts.append(
                    {
                        "attempt": attempt,
                        "error": final_error,
                    }
                )

                print(
                    f"[RETRY] attempt={attempt} error={final_error}",
                    flush=True,
                )

                if attempt < MAX_ATTEMPTS:
                    await asyncio.sleep(retry_delay_seconds(attempt))
            else:
                raise AssertionError("Poison message was accepted")

        dead_letter = make_dead_letter(
            source_message.value,
            error=final_error,
            attempts=MAX_ATTEMPTS,
            source_topic=TEST_TOPIC,
        )

        dlq_metadata = await producer.send_and_wait(
            DEAD_LETTER_TOPIC,
            dead_letter,
            key=correlation_id.encode("utf-8"),
        )

        await source_consumer.commit()

        dlq_message = await asyncio.wait_for(
            dlq_consumer.getone(),
            timeout=30,
        )
        await dlq_consumer.commit()

        evidence = {
            "correlation_id": correlation_id,
            "source_topic": TEST_TOPIC,
            "source_partition": (sent.partition),
            "source_offset": sent.offset,
            "max_attempts": MAX_ATTEMPTS,
            "attempts": attempts,
            "source_offset_committed": True,
            "dead_letter_topic": (DEAD_LETTER_TOPIC),
            "dead_letter_partition": (dlq_metadata.partition),
            "dead_letter_offset": (dlq_metadata.offset),
            "dead_letter_message": (dlq_message.value),
            "dead_letter_verified": (
                dlq_message.value.get("correlation_id") == correlation_id
                and dlq_message.value.get("status") == "dead_letter"
                and dlq_message.value.get("attempts") == MAX_ATTEMPTS
            ),
        }

        OUTPUT_PATH.write_text(
            json.dumps(
                evidence,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        assert len(attempts) == MAX_ATTEMPTS
        assert evidence["dead_letter_verified"]

        print("HOMEWORK 8 PART 3: POISON MESSAGE AND DLQ")
        print("=" * 60)
        print(f"Retry attempts:          {len(attempts)}/{MAX_ATTEMPTS}")
        print(f"Final error:             {final_error}")
        print("Source offset committed: True")
        print(f"Dead-letter status:      {dlq_message.value['status']}")
        print(f"Dead-letter topic:       {DEAD_LETTER_TOPIC}")
        print("Correlation ID preserved: True")
        print("=" * 60)
        print("PASS: POISON MESSAGE RETRIED THREE TIMES")
        print("PASS: FAILED MESSAGE SENT TO DEAD-LETTER TOPIC")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        await producer.stop()
        await source_consumer.stop()
        await dlq_consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
