"""Kafka worker for municipal-transit incident operations."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from pydantic import ValidationError

from hw8_kafka.config import (
    ENTITY_REQUEST_TOPIC,
    ENTITY_WORKER_GROUP,
    KAFKA_BOOTSTRAP_SERVERS,
)
from hw8_kafka.schemas import IncidentData, KafkaRequest

INCIDENTS: dict[str, dict[str, Any]] = {}


def validation_message(
    error: ValidationError,
) -> str:
    """Return one concise Pydantic validation message."""

    first_error = error.errors()[0]
    location = ".".join(str(item) for item in first_error["loc"])
    message = first_error["msg"]

    return f"{location}: {message}"


def create_incident(
    data: dict[str, Any],
) -> dict[str, Any]:
    """Validate and store one incident."""

    try:
        validated = IncidentData.model_validate(data)
    except ValidationError as error:
        return {
            "success": False,
            "error": validation_message(error),
        }

    entity_id = str(uuid.uuid4())
    incident = {
        "entity_id": entity_id,
        **validated.model_dump(),
    }
    INCIDENTS[entity_id] = incident

    return {
        "success": True,
        "entity_id": entity_id,
        "message": "Entity created",
    }


def get_incident(
    data: dict[str, Any],
) -> dict[str, Any]:
    """Return one stored incident by entity ID."""

    entity_id = data.get("entity_id")

    if not isinstance(entity_id, str) or not entity_id.strip():
        return {
            "success": False,
            "error": "entity_id is required",
        }

    entity_id = entity_id.strip()

    if entity_id not in INCIDENTS:
        return {
            "success": False,
            "error": "Entity not found",
        }

    return {
        "success": True,
        "entity": INCIDENTS[entity_id],
    }


def process_operation(
    operation: str,
    data: dict[str, Any],
) -> dict[str, Any]:
    """Process one supported incident operation."""

    if operation == "CREATE_INCIDENT":
        return create_incident(data)

    if operation == "GET_INCIDENT":
        return get_incident(data)

    return {
        "success": False,
        "error": "Unknown operation",
    }


def process_request(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Validate an envelope and preserve its correlation ID."""

    correlation_id = payload.get(
        "correlation_id",
        "missing-correlation-id",
    )

    try:
        request = KafkaRequest.model_validate(payload)
    except ValidationError as error:
        return {
            "correlation_id": correlation_id,
            "success": False,
            "error": validation_message(error),
        }

    result = process_operation(
        request.operation,
        request.data,
    )

    return {
        "correlation_id": request.correlation_id,
        **result,
    }


async def run_worker() -> None:
    """Consume requests and publish correlated responses."""

    consumer = AIOKafkaConsumer(
        ENTITY_REQUEST_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=ENTITY_WORKER_GROUP,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    await consumer.start()
    await producer.start()

    print(
        "Consumer is ready and listening...",
        flush=True,
    )
    print(
        f"[WORKER] Request topic: {ENTITY_REQUEST_TOPIC}",
        flush=True,
    )

    try:
        async for message in consumer:
            payload = message.value
            reply_to = payload.get("reply_to")

            print(
                "[WORKER] RECEIVED "
                f"topic={message.topic} "
                f"partition={message.partition} "
                f"offset={message.offset}",
                flush=True,
            )
            print(
                "[WORKER] REQUEST "
                + json.dumps(
                    payload,
                    sort_keys=True,
                ),
                flush=True,
            )

            response = process_request(payload)

            print(
                "[WORKER] PROCESSED "
                f"operation={payload.get('operation')} "
                f"correlation_id="
                f"{response['correlation_id']} "
                f"success={response['success']}",
                flush=True,
            )

            if not isinstance(reply_to, str) or not reply_to.strip():
                print(
                    "[WORKER] ERROR missing reply_to; response not published",
                    flush=True,
                )
                await consumer.commit()
                continue

            metadata = await producer.send_and_wait(
                reply_to,
                response,
            )

            print(
                "[WORKER] REPLIED "
                f"topic={metadata.topic} "
                f"partition={metadata.partition} "
                f"offset={metadata.offset}",
                flush=True,
            )
            print(
                "[WORKER] RESPONSE "
                + json.dumps(
                    response,
                    sort_keys=True,
                ),
                flush=True,
            )

            await consumer.commit()
            print(
                "[WORKER] OFFSET COMMITTED",
                flush=True,
            )
    finally:
        await consumer.stop()
        await producer.stop()


def main() -> None:
    """Run the Kafka worker."""

    asyncio.run(run_worker())


if __name__ == "__main__":
    main()
