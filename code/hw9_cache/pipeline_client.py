"""Client for the existing HW8 Kafka agent pipeline."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

from aiokafka import (
    AIOKafkaConsumer,
    AIOKafkaProducer,
)
from hw8_kafka.config import (
    FINAL_TOPIC,
    INBOX_TOPIC,
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
)


async def ask_hw8_pipeline(
    question: str,
    *,
    timeout_seconds: float = 300.0,
) -> dict[str, Any]:
    """Send one question through Planner, Writer, Reviewer."""

    correlation_id = str(uuid.uuid4())

    consumer = AIOKafkaConsumer(
        FINAL_TOPIC,
        bootstrap_servers=(KAFKA_BOOTSTRAP_SERVERS),
        group_id=(f"{PREFIX}_hw9_ingress_{correlation_id}"),
        auto_offset_reset="latest",
        enable_auto_commit=False,
        session_timeout_ms=45000,
        heartbeat_interval_ms=3000,
        max_poll_interval_ms=900000,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )

    producer = AIOKafkaProducer(
        bootstrap_servers=(KAFKA_BOOTSTRAP_SERVERS),
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    consumer_started = False
    producer_started = False

    try:
        await consumer.start()
        consumer_started = True

        await producer.start()
        producer_started = True
        request = {
            "correlation_id": (correlation_id),
            "question": question,
        }

        metadata = await producer.send_and_wait(
            INBOX_TOPIC,
            request,
            key=correlation_id.encode("utf-8"),
        )

        print(
            "[INGRESS] CACHE MISS - "
            "sent to HW8 pipeline "
            f"partition={metadata.partition} "
            f"offset={metadata.offset} "
            f"correlation_id={correlation_id}",
            flush=True,
        )

        async def wait_for_match() -> dict[str, Any]:
            async for message in consumer:
                payload = message.value

                if payload.get("correlation_id") != correlation_id:
                    continue

                await consumer.commit()

                print(
                    f"[INGRESS] Final answer received correlation_id={correlation_id}",
                    flush=True,
                )

                return payload

            raise RuntimeError("Final-topic consumer stopped")

        result = await asyncio.wait_for(
            wait_for_match(),
            timeout=timeout_seconds,
        )

        if result.get("status") != "approved":
            raise ValueError("Pipeline did not approve the answer")

        if not result.get("answer"):
            raise ValueError("Pipeline returned no answer")

        return result
    finally:
        if producer_started:
            await producer.stop()

        if consumer_started:
            await consumer.stop()
