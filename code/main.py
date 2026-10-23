"""Shared FastAPI backend for DATA 260 Homeworks 1 through 4."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from hw4_backend.auth import router as hw4_auth_router
from hw4_backend.crud import router as hw4_crud_router
from hw4_backend.database import Base, engine
from hw4_backend.nplus1 import router as hw4_benchmark_router
from hw5_backend.agencies import router as hw5_agency_router
from hw6_backend.incident_documents import (
    router as hw6_incident_router,
)
from hw6_backend.memory_routes import (
    router as hw6_memory_router,
)
from hw7_backend.auth import router as hw7_auth_router
from hw7_react.routes import router as hw7_react_router
from pydantic import BaseModel, field_validator
from routers.auth import router as auth_router
from starlette.middleware.sessions import SessionMiddleware

PORT_BASE = 8682
STATIC_DIR = Path(__file__).resolve().parent / "web_application"

Category = Literal[
    "Service Delay",
    "Vehicle Breakdown",
    "Traffic Collision",
    "Safety Incident",
]


class IncidentCreate(BaseModel):
    incidentTitle: str
    routeNumber: str
    submitterEmail: str
    incidentDescription: str
    incidentCategory: Category
    termsAccepted: bool

    @field_validator(
        "incidentTitle",
        "routeNumber",
        "submitterEmail",
        "incidentDescription",
    )
    @classmethod
    def fields_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("This field cannot be blank")

        return cleaned

    @field_validator("incidentDescription")
    @classmethod
    def description_must_be_long_enough(cls, value: str) -> str:
        if len(value) <= 25:
            raise ValueError(
                "Incident description must contain more than 25 characters"
            )

        return value

    @field_validator("termsAccepted")
    @classmethod
    def terms_must_be_accepted(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("Terms and conditions must be accepted")

        return value


class IncidentUpdate(BaseModel):
    incidentTitle: str
    routeNumber: str

    @field_validator("incidentTitle", "routeNumber")
    @classmethod
    def fields_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("This field cannot be blank")

        return cleaned


class Incident(IncidentCreate):
    id: int
    submissionDate: str


app = FastAPI(
    title="Municipal Transit Incident API",
    version="2.0.0",
)

Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "s6082-hw3-development-secret",
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    session_cookie="s6082_session",
    max_age=120,
    same_site="lax",
    https_only=True,
)

app.include_router(auth_router)
app.include_router(hw4_auth_router)
app.include_router(hw7_auth_router)
app.include_router(hw7_react_router)
app.include_router(hw4_crud_router)
app.include_router(hw4_benchmark_router)
app.include_router(hw5_agency_router)
app.include_router(hw6_incident_router)
app.include_router(hw6_memory_router)

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


incidents: list[Incident] = [
    Incident(
        id=1,
        incidentTitle="Route 22 Downtown Service Delay",
        routeNumber="22",
        submitterEmail="dispatcher@sanjoseca.gov",
        incidentDescription=(
            "Route 22 is delayed downtown because of road construction."
        ),
        incidentCategory="Service Delay",
        termsAccepted=True,
        submissionDate="2026-09-01T09:00:00+00:00",
    ),
    Incident(
        id=2,
        incidentTitle="Route 64 Vehicle Breakdown",
        routeNumber="64",
        submitterEmail="operator@sanjoseca.gov",
        incidentDescription=("A transit vehicle broke down near the central station."),
        incidentCategory="Vehicle Breakdown",
        termsAccepted=True,
        submissionDate="2026-09-01T10:00:00+00:00",
    ),
]


@app.get("/incidents")
def incident_manager() -> FileResponse:
    """Return the existing municipal transit incident manager."""

    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/incidents", response_model=list[Incident])
def list_incidents(
    search: str = Query(default="", max_length=100),
) -> list[Incident]:
    """List incidents, optionally filtered by title or route."""

    term = search.strip().casefold()

    if not term:
        return incidents

    return [
        incident
        for incident in incidents
        if term in incident.incidentTitle.casefold()
        or term in incident.routeNumber.casefold()
    ]


@app.post(
    "/api/incidents",
    response_model=Incident,
    status_code=201,
)
def create_incident(data: IncidentCreate) -> Incident:
    """Create a municipal transit incident."""

    new_id = (
        max(
            (incident.id for incident in incidents),
            default=0,
        )
        + 1
    )

    new_incident = Incident(
        id=new_id,
        **data.model_dump(),
        submissionDate=datetime.now(UTC).isoformat(),
    )

    incidents.append(new_incident)
    return new_incident


@app.put("/api/incidents/1", response_model=Incident)
def update_incident_one(data: IncidentUpdate) -> Incident:
    """Update the primary and secondary fields of record ID 1."""

    incident = next(
        (current for current in incidents if current.id == 1),
        None,
    )

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident ID 1 was not found",
        )

    incident.incidentTitle = data.incidentTitle
    incident.routeNumber = data.routeNumber
    return incident


@app.delete("/api/incidents/highest", response_model=Incident)
def delete_highest_incident() -> Incident:
    """Delete and return the incident with the highest ID."""

    if not incidents:
        raise HTTPException(
            status_code=404,
            detail="No incidents are available to delete",
        )

    highest = max(incidents, key=lambda incident: incident.id)
    incidents.remove(highest)
    return highest


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=PORT_BASE,
        reload=True,
        app_dir=str(Path(__file__).resolve().parent),
    )
