"""Database-backed incident CRUD routes for DATA 260 HW4."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session as DatabaseSession
from sqlalchemy.orm import selectinload

from hw4_backend.auth import get_current_user
from hw4_backend.database import get_db
from hw4_backend.models import Incident, User
from hw4_backend.schemas import (
    DeleteResponse,
    IncidentCreate,
    IncidentResponse,
    IncidentUpdate,
)


router = APIRouter(
    prefix="/api/hw4/incidents",
    tags=["HW4 incidents"],
)


@router.get(
    "",
    response_model=list[IncidentResponse],
)
def list_incidents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    search: str = Query(default="", max_length=100),
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[Incident]:
    """Return a paginated incident list with related notes."""

    statement = (
        select(Incident)
        .options(selectinload(Incident.notes))
        .order_by(Incident.id.desc())
    )

    cleaned_search = search.strip()

    if cleaned_search:
        search_pattern = f"%{cleaned_search}%"

        statement = statement.where(
            or_(
                Incident.incident_title.ilike(search_pattern),
                Incident.route_number.ilike(search_pattern),
            )
        )

    statement = statement.offset(
        (page - 1) * page_size
    ).limit(page_size)

    return list(database.scalars(statement).all())


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def get_incident(
    incident_id: int,
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> Incident:
    """Return one incident and its related notes."""

    incident = database.scalar(
        select(Incident)
        .options(selectinload(Incident.notes))
        .where(Incident.id == incident_id)
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident was not found",
        )

    return incident


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(
    data: IncidentCreate,
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> Incident:
    """Create a municipal-transit incident."""

    incident = Incident(
        **data.model_dump(),
    )

    database.add(incident)
    database.commit()
    database.refresh(incident)

    return database.scalar(
        select(Incident)
        .options(selectinload(Incident.notes))
        .where(Incident.id == incident.id)
    )


@router.put(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def update_incident(
    incident_id: int,
    data: IncidentUpdate,
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> Incident:
    """Update the primary and secondary fields of an incident."""

    incident = database.get(Incident, incident_id)

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident was not found",
        )

    incident.incident_title = data.incident_title
    incident.route_number = data.route_number

    database.commit()
    database.refresh(incident)

    return database.scalar(
        select(Incident)
        .options(selectinload(Incident.notes))
        .where(Incident.id == incident_id)
    )


@router.delete(
    "/{incident_id}",
    response_model=DeleteResponse,
)
def delete_incident(
    incident_id: int,
    database: DatabaseSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> DeleteResponse:
    """Delete an incident and its related notes."""

    incident = database.get(Incident, incident_id)

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident was not found",
        )

    database.delete(incident)
    database.commit()

    return DeleteResponse(
        deleted=True,
        incident_id=incident_id,
    )