"""N+1 and optimized retrieval comparison for DATA 260 HW4."""

from __future__ import annotations

import time
from typing import Any, Callable

from fastapi import APIRouter, Depends, Query
from sqlalchemy import event, select
from sqlalchemy.orm import Session as DatabaseSession
from sqlalchemy.orm import joinedload

from hw4_backend.auth import get_current_user
from hw4_backend.database import engine, get_db
from hw4_backend.models import Incident, IncidentNote, User


router = APIRouter(
    prefix="/api/hw4/benchmark",
    tags=["HW4 N+1 benchmark"],
)


def serialize_incident(
    incident: Incident,
    notes: list[IncidentNote],
) -> dict[str, Any]:
    """Convert an incident and its notes into JSON-compatible data."""

    return {
        "id": incident.id,
        "incident_title": incident.incident_title,
        "route_number": incident.route_number,
        "submitter_email": incident.submitter_email,
        "description": incident.description,
        "category": incident.category,
        "created_at": incident.created_at.isoformat(),
        "notes": [
            {
                "id": note.id,
                "incident_id": note.incident_id,
                "note_text": note.note_text,
                "created_at": note.created_at.isoformat(),
            }
            for note in notes
        ],
    }


def measure_sql(
    operation: Callable[[], list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], int, float]:
    """Run an operation while counting its SQL statements."""

    statement_count = 0

    def count_statement(
        _connection,
        _cursor,
        _statement,
        _parameters,
        _context,
        _executemany,
    ) -> None:
        nonlocal statement_count
        statement_count += 1

    event.listen(
        engine,
        "before_cursor_execute",
        count_statement,
    )

    started = time.perf_counter()

    try:
        records = operation()
    finally:
        latency_ms = (
            time.perf_counter() - started
        ) * 1000

        event.remove(
            engine,
            "before_cursor_execute",
            count_statement,
        )

    return records, statement_count, latency_ms


def run_n_plus_one(
    database: DatabaseSession,
    page_size: int,
) -> dict[str, Any]:
    """Load incidents, then issue one note query per incident."""

    def operation() -> list[dict[str, Any]]:
        incidents = list(
            database.scalars(
                select(Incident)
                .order_by(Incident.id)
                .limit(page_size)
            ).all()
        )

        records = []

        for incident in incidents:
            notes = list(
                database.scalars(
                    select(IncidentNote)
                    .where(
                        IncidentNote.incident_id
                        == incident.id
                    )
                    .order_by(IncidentNote.id)
                ).all()
            )

            records.append(
                serialize_incident(incident, notes)
            )

        return records

    records, statement_count, latency_ms = measure_sql(
        operation
    )

    return {
        "version": "n_plus_one",
        "page_size": page_size,
        "record_count": len(records),
        "sql_statements": statement_count,
        "latency_ms": round(latency_ms, 4),
        "records": records,
    }


def run_optimized(
    database: DatabaseSession,
    page_size: int,
) -> dict[str, Any]:
    """Load incidents and related notes with eager loading."""

    def operation() -> list[dict[str, Any]]:
        incidents = list(
            database.scalars(
                select(Incident)
                .options(joinedload(Incident.notes))
                .order_by(Incident.id)
                .limit(page_size)
            )
            .unique()
            .all()
        )

        return [
            serialize_incident(
                incident,
                list(incident.notes),
            )
            for incident in incidents
        ]

    records, statement_count, latency_ms = measure_sql(
        operation
    )

    return {
        "version": "optimized",
        "page_size": page_size,
        "record_count": len(records),
        "sql_statements": statement_count,
        "latency_ms": round(latency_ms, 4),
        "records": records,
    }


@router.get("/n-plus-one")
def n_plus_one_endpoint(
    page_size: int = Query(
        default=10,
        ge=1,
        le=200,
    ),
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Expose the intentionally inefficient version."""

    return run_n_plus_one(database, page_size)


@router.get("/optimized")
def optimized_endpoint(
    page_size: int = Query(
        default=10,
        ge=1,
        le=200,
    ),
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Expose the corrected eager-loading version."""

    return run_optimized(database, page_size)