"""Shared Kafka runtime for separate HW8 agent processes."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

from aiokafka import (
    AIOKafkaConsumer,
    AIOKafkaProducer,
)

from hw8_kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
)

Processor = Callable[
    [dict[str, Any]],
    dict[str, Any],
]


async def run_agent(
    *,
    agent_name: str,
    input_topic: str,
    output_topic: str,
    group_id: str,
    processor: Processor,
) -> None:
    """Consume, process, publish, and then commit."""

    consumer = AIOKafkaConsumer(
        input_topic,
        bootstrap_servers=(KAFKA_BOOTSTRAP_SERVERS),
        group_id=group_id,
        auto_offset_reset="earliest",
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

    await consumer.start()
    await producer.start()

    print(
        f"[{agent_name}] READY input={input_topic} output={output_topic}",
        flush=True,
    )

    try:
        async for message in consumer:
            payload = message.value
            correlation_id = payload.get("correlation_id")

            print(
                f"[{agent_name}] RECEIVED "
                f"topic={message.topic} "
                f"partition={message.partition} "
                f"offset={message.offset} "
                f"correlation_id="
                f"{correlation_id}",
                flush=True,
            )

            result = await asyncio.to_thread(
                processor,
                payload,
            )

            if result.get("correlation_id") != correlation_id:
                raise ValueError("Processor changed correlation_id")

            metadata = await producer.send_and_wait(
                output_topic,
                result,
                key=str(correlation_id).encode("utf-8"),
            )

            print(
                f"[{agent_name}] SENT "
                f"topic={metadata.topic} "
                f"partition={metadata.partition} "
                f"offset={metadata.offset} "
                f"correlation_id="
                f"{correlation_id}",
                flush=True,
            )
            print(
                f"[{agent_name}] MESSAGE "
                + json.dumps(
                    result,
                    sort_keys=True,
                ),
                flush=True,
            )

            await consumer.commit()

            print(
                f"[{agent_name}] OFFSET COMMITTED",
                flush=True,
            )
    finally:
        await consumer.stop()
        await producer.stop()
