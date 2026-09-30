"""Pydantic schemas for DATA 260 HW4 and HW5."""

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


def clean_required_text(value: str) -> str:
    """Remove surrounding whitespace and reject blank text."""

    cleaned = value.strip()

    if not cleaned:
        raise ValueError("This field cannot be blank")

    return cleaned


def clean_email(value: str) -> str:
    """Normalize and perform basic email validation."""

    cleaned = value.strip().lower()

    if (
        "@" not in cleaned
        or cleaned.startswith("@")
        or cleaned.endswith("@")
    ):
        raise ValueError("A valid email address is required")

    return cleaned


class LoginRequest(BaseModel):
    """Credentials submitted by the React login form."""

    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return clean_email(value)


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


class TransitAgencyCreate(BaseModel):
    """Data required to create a transit agency."""

    agency_name: str = Field(min_length=2, max_length=150)
    service_area: str = Field(min_length=2, max_length=200)
    contact_email: str = Field(min_length=5, max_length=255)

    @field_validator("agency_name", "service_area")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return clean_required_text(value)

    @field_validator("contact_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return clean_email(value)


class TransitAgencyUpdate(TransitAgencyCreate):
    """Data permitted when updating a transit agency."""


class TransitAgencyResponse(BaseModel):
    """Transit agency returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    agency_name: str
    service_area: str
    contact_email: str
    created_at: datetime
    updated_at: datetime


class IncidentCreate(BaseModel):
    """Data required to create an incident."""

    incident_code: str = Field(
        min_length=5,
        max_length=20,
        pattern=r"^[A-Z0-9-]+$",
    )
    incident_title: str = Field(min_length=3, max_length=200)
    route_number: str = Field(min_length=1, max_length=20)
    submitter_email: str = Field(min_length=5, max_length=255)
    description: str = Field(min_length=26, max_length=5000)
    category: IncidentCategory
    affected_vehicle_count: int = Field(default=1, ge=0, le=1000)
    agency_id: int = Field(gt=0)

    @field_validator(
        "incident_code",
        "incident_title",
        "route_number",
        "description",
    )
    @classmethod
    def strip_text_fields(cls, value: str) -> str:
        return clean_required_text(value)

    @field_validator("incident_code", mode="before")
    @classmethod
    def normalize_incident_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("submitter_email")
    @classmethod
    def validate_submitter_email(cls, value: str) -> str:
        return clean_email(value)


class IncidentUpdate(IncidentCreate):
    """Complete incident data accepted by the update endpoint."""


class IncidentNoteResponse(BaseModel):
    """Related note returned with an incident."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    note_text: str
    created_at: datetime


class IncidentResponse(BaseModel):
    """Incident and its related agency returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_code: str
    incident_title: str
    route_number: str
    submitter_email: str
    description: str
    category: str
    affected_vehicle_count: int
    agency_id: int
    created_at: datetime
    updated_at: datetime
    agency: TransitAgencyResponse
    notes: list[IncidentNoteResponse] = Field(default_factory=list)


class DeleteResponse(BaseModel):
    """Confirmation returned after deleting an incident."""

    deleted: bool
    incident_id: int


class DeleteAgencyResponse(BaseModel):
    """Confirmation returned after deleting a transit agency."""

    deleted: bool
    agency_id: int