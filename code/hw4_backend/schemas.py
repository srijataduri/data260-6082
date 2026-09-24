"""Pydantic request and response schemas for DATA 260 HW4."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


IncidentCategory = Literal[
    "Service Delay",
    "Vehicle Breakdown",
    "Traffic Collision",
    "Safety Incident",
]


class LoginRequest(BaseModel):
    """Credentials submitted by the React login form."""

    email: str = Field(
        min_length=5,
        max_length=255,
    )
    password: str = Field(
        min_length=8,
        max_length=128,
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()

        if "@" not in cleaned:
            raise ValueError("A valid email address is required")

        return cleaned


class UserResponse(BaseModel):
    """Safe user information returned to React."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class AuthenticationResponse(BaseModel):
    """Authentication status returned to React."""

    authenticated: bool
    user: UserResponse | None = None


class IncidentCreate(BaseModel):
    """Data required to create an incident."""

    incident_title: str = Field(
        min_length=3,
        max_length=200,
    )
    route_number: str = Field(
        min_length=1,
        max_length=20,
    )
    submitter_email: str = Field(
        min_length=5,
        max_length=255,
    )
    description: str = Field(
        min_length=26,
        max_length=5000,
    )
    category: IncidentCategory

    @field_validator(
        "incident_title",
        "route_number",
        "submitter_email",
        "description",
    )
    @classmethod
    def strip_text_fields(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("This field cannot be blank")

        return cleaned

    @field_validator("submitter_email")
    @classmethod
    def validate_submitter_email(cls, value: str) -> str:
        cleaned = value.strip().lower()

        if "@" not in cleaned:
            raise ValueError("A valid email address is required")

        return cleaned


class IncidentUpdate(BaseModel):
    """Primary and secondary fields updated by the React form."""

    incident_title: str = Field(
        min_length=3,
        max_length=200,
    )
    route_number: str = Field(
        min_length=1,
        max_length=20,
    )

    @field_validator("incident_title", "route_number")
    @classmethod
    def strip_update_fields(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("This field cannot be blank")

        return cleaned


class IncidentNoteResponse(BaseModel):
    """Related note returned with an incident."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    note_text: str
    created_at: datetime


class IncidentResponse(BaseModel):
    """Incident returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_title: str
    route_number: str
    submitter_email: str
    description: str
    category: str
    created_at: datetime
    notes: list[IncidentNoteResponse] = []


class DeleteResponse(BaseModel):
    """Confirmation returned after deleting an incident."""

    deleted: bool
    incident_id: int