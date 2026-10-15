"""Pydantic schemas for HW6 MongoDB incident documents."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class IncidentStatus(str, Enum):
    """Allowed incident workflow states."""

    REPORTED = "Reported"
    UNDER_REVIEW = "Under Review"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class IncidentCategory(str, Enum):
    """Allowed municipal-transit incident categories."""

    SERVICE_DELAY = "Service Delay"
    VEHICLE_BREAKDOWN = "Vehicle Breakdown"
    TRAFFIC_COLLISION = "Traffic Collision"
    SAFETY_INCIDENT = "Safety Incident"


class IncidentBase(BaseModel):
    """Fields shared by create and response schemas."""

    incident_title: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    status: IncidentStatus = IncidentStatus.REPORTED

    category: IncidentCategory

    occurred_at: datetime

    @field_validator("incident_title", mode="before")
    @classmethod
    def clean_incident_title(cls, value: object) -> object:
        """Remove surrounding whitespace from the title."""

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("description", mode="before")
    @classmethod
    def clean_description(cls, value: object) -> object:
        """Normalize a blank optional description to None."""

        if isinstance(value, str):
            cleaned = value.strip()

            if not cleaned:
                return None

            return cleaned

        return value

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(
        cls,
        value: datetime,
    ) -> datetime:
        """Store incident timestamps as timezone-aware UTC."""

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)


class IncidentCreate(IncidentBase):
    """Request body for creating an incident document."""


class IncidentUpdate(BaseModel):
    """Request body for updating an incident document."""

    incident_title: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    status: IncidentStatus | None = None

    category: IncidentCategory | None = None

    occurred_at: datetime | None = None

    @field_validator("incident_title", mode="before")
    @classmethod
    def clean_incident_title(cls, value: object) -> object:
        """Remove surrounding whitespace from an updated title."""

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("description", mode="before")
    @classmethod
    def clean_description(cls, value: object) -> object:
        """Normalize a blank updated description to None."""

        if isinstance(value, str):
            cleaned = value.strip()

            if not cleaned:
                return None

            return cleaned

        return value

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        """Store updated timestamps as timezone-aware UTC."""

        if value is None:
            return None

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> Self:
        """Reject an empty update request."""

        if not self.model_fields_set:
            raise ValueError(
                "At least one incident field must be provided"
            )

        return self


class IncidentResponse(IncidentBase):
    """Incident document returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: str

    created_at: datetime

    updated_at: datetime


class DeleteIncidentResponse(BaseModel):
    """Response returned after deleting an incident."""

    message: str

    deleted_id: str