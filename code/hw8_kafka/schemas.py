"""Message and incident schemas for Homework 8."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

IncidentCategory = Literal[
    "Service Delay",
    "Vehicle Breakdown",
    "Traffic Collision",
    "Safety Incident",
]


class IncidentData(BaseModel):
    """Validated municipal-transit incident data."""

    model_config = ConfigDict(extra="forbid")

    incident_title: str = Field(
        min_length=3,
        max_length=150,
    )
    category: IncidentCategory
    route_number: str = Field(
        min_length=1,
        max_length=30,
    )
    description: str = Field(
        min_length=10,
        max_length=1000,
    )
    affected_vehicle_count: int = Field(
        ge=1,
        le=1000,
    )

    @field_validator(
        "incident_title",
        "route_number",
        "description",
    )
    @classmethod
    def text_must_not_be_blank(
        cls,
        value: str,
    ) -> str:
        """Strip text and reject whitespace-only values."""

        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Value cannot be blank")

        return cleaned


class KafkaRequest(BaseModel):
    """Required Kafka request-message envelope."""

    model_config = ConfigDict(extra="forbid")

    correlation_id: str = Field(min_length=1)
    reply_to: str = Field(min_length=1)
    operation: str = Field(min_length=1)
    data: dict[str, Any]


class KafkaResponse(BaseModel):
    """Kafka response envelope preserving correlation ID."""

    model_config = ConfigDict(extra="allow")

    correlation_id: str = Field(min_length=1)
    success: bool
