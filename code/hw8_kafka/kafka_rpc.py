"""Kafka request/response client used by the HW8 API."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from hw8_kafka.config import (
    API_RESPONSE_GROUP,
    ENTITY_REQUEST_TOPIC,
    ENTITY_RESPONSE_TOPIC,
    KAFKA_BOOTSTRAP_SERVERS,
)

TIMEOUT_SECONDS = 15


class KafkaRPC:
    """Match Kafka responses to pending API requests."""

    def __init__(self) -> None:
        self.producer: AIOKafkaProducer | None = None
        self.consumer: AIOKafkaConsumer | None = None
        self.consumer_task: asyncio.Task[None] | None = None
        self.pending: dict[
            str,
            asyncio.Future[dict[str, Any]],
        ] = {}

    async def start(self) -> None:
        """Start the Kafka producer and response consumer."""

        self.producer = AIOKafkaProducer(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        )
        self.consumer = AIOKafkaConsumer(
            ENTITY_RESPONSE_TOPIC,
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            group_id=API_RESPONSE_GROUP,
            auto_offset_reset="latest",
            enable_auto_commit=True,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
        )

        await self.producer.start()
        await self.consumer.start()

        self.consumer_task = asyncio.create_task(self.consume_responses())

        print(
            "[API] Kafka RPC started",
            flush=True,
        )
        print(
            f"[API] Listening on {ENTITY_RESPONSE_TOPIC}",
            flush=True,
        )

    async def stop(self) -> None:
        """Stop Kafka resources cleanly."""

        if self.consumer_task is not None:
            self.consumer_task.cancel()

            try:
                await self.consumer_task
            except asyncio.CancelledError:
                pass

        if self.consumer is not None:
            await self.consumer.stop()

        if self.producer is not None:
            await self.producer.stop()

        print(
            "[API] Kafka RPC stopped",
            flush=True,
        )

    async def consume_responses(self) -> None:
        """Consume responses and resolve matching futures."""

        if self.consumer is None:
            raise RuntimeError("Kafka response consumer is not started")

        async for message in self.consumer:
            response = message.value
            correlation_id = response.get("correlation_id")

            print(
                "[API] RESPONSE RECEIVED "
                f"topic={message.topic} "
                f"partition={message.partition} "
                f"offset={message.offset}",
                flush=True,
            )
            print(
                "[API] RESPONSE "
                + json.dumps(
                    response,
                    sort_keys=True,
                ),
                flush=True,
            )

            future = self.pending.pop(
                correlation_id,
                None,
            )

            if future is None:
                print(
                    f"[API] UNMATCHED RESPONSE correlation_id={correlation_id}",
                    flush=True,
                )
                continue

            if not future.done():
                future.set_result(response)

    async def make_request(
        self,
        operation: str,
        data: dict[str, Any],
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Send one request and await its correlated response."""

        if self.producer is None:
            raise RuntimeError("Kafka request producer is not started")

        request_id = correlation_id if correlation_id is not None else str(uuid.uuid4())

        if request_id in self.pending:
            raise ValueError("correlation_id already has a pending request")

        request = {
            "correlation_id": request_id,
            "reply_to": ENTITY_RESPONSE_TOPIC,
            "operation": operation,
            "data": data,
        }

        loop = asyncio.get_running_loop()
        future: asyncio.Future[dict[str, Any]] = loop.create_future()
        self.pending[request_id] = future

        print(
            "[API] REQUEST SEND "
            f"topic={ENTITY_REQUEST_TOPIC} "
            f"operation={operation} "
            f"correlation_id={request_id}",
            flush=True,
        )
        print(
            "[API] REQUEST "
            + json.dumps(
                request,
                sort_keys=True,
            ),
            flush=True,
        )

        metadata = await self.producer.send_and_wait(
            ENTITY_REQUEST_TOPIC,
            request,
        )

        print(
            "[API] REQUEST SENT "
            f"topic={metadata.topic} "
            f"partition={metadata.partition} "
            f"offset={metadata.offset}",
            flush=True,
        )

        try:
            response = await asyncio.wait_for(
                future,
                timeout=TIMEOUT_SECONDS,
            )
        except TimeoutError:
            self.pending.pop(
                request_id,
                None,
            )

            response = {
                "correlation_id": request_id,
                "success": False,
                "error": "Kafka response timed out",
            }

        print(
            "[API] CLIENT RESPONSE "
            + json.dumps(
                response,
                sort_keys=True,
            ),
            flush=True,
        )

        return response
