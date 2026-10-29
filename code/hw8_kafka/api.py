"""FastAPI wrapper for the Homework 8 Kafka service."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from hw8_kafka.config import (
    ENTITY_REQUEST_TOPIC,
    ENTITY_RESPONSE_TOPIC,
    PORT_BASE,
    PREFIX,
)
from hw8_kafka.kafka_rpc import KafkaRPC

rpc = KafkaRPC()


class OperationRequest(BaseModel):
    """HTTP request forwarded through Kafka."""

    model_config = ConfigDict(extra="forbid")

    operation: str = Field(min_length=1)
    data: dict[str, Any]
    correlation_id: str | None = None


@asynccontextmanager
async def lifespan(
    app: FastAPI,
) -> AsyncIterator[None]:
    """Start and stop the Kafka RPC client."""

    del app

    await rpc.start()

    print(
        f"[API] Server started at http://127.0.0.1:{PORT_BASE}",
        flush=True,
    )

    try:
        yield
    finally:
        await rpc.stop()


app = FastAPI(
    title="HW8 Municipal Transit Kafka API",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root() -> dict[str, Any]:
    """Return service configuration."""

    return {
        "service": ("HW8 Municipal Transit Kafka API"),
        "prefix": PREFIX,
        "port": PORT_BASE,
        "request_topic": ENTITY_REQUEST_TOPIC,
        "response_topic": ENTITY_RESPONSE_TOPIC,
    }


@app.get("/health")
async def health() -> dict[str, Any]:
    """Return a lightweight service health response."""

    return {
        "success": True,
        "kafka_rpc_started": (rpc.producer is not None and rpc.consumer is not None),
    }


@app.post("/api/hw8/incidents")
async def incident_operation(
    request: OperationRequest,
) -> dict[str, Any]:
    """Forward an incident operation through Kafka."""

    return await rpc.make_request(
        operation=request.operation,
        data=request.data,
        correlation_id=request.correlation_id,
    )
