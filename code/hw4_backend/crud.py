"""Database-backed incident CRUD routes for DATA 260 HW5."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from hw7_backend.auth import require_roles
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DatabaseSession
from sqlalchemy.orm import selectinload

from hw4_backend.database import get_db
from hw4_backend.models import Incident, TransitAgency, User
from hw4_backend.schemas import (
    DeleteResponse,
    IncidentCreate,
    IncidentResponse,
    IncidentUpdate,
)

router = APIRouter(
    prefix="/api/hw5/incidents",
    tags=["HW5 incidents"],
)

ReadAuthorizedUser = Annotated[
    User,
    Depends(require_roles("reader", "writer", "moderator")),
]
WriteAuthorizedUser = Annotated[
    User,
    Depends(require_roles("writer", "moderator")),
]
ModeratorUser = Annotated[
    User,
    Depends(require_roles("moderator")),
]
DatabaseDependency = Annotated[
    DatabaseSession,
    Depends(get_db),
]


def incident_with_relationships(incident_id: int):
    """Build a query that includes the agency and notes."""

    return (
        select(Incident)
        .options(
            selectinload(Incident.agency),
            selectinload(Incident.notes),
        )
        .where(Incident.id == incident_id)
    )


def require_agency(
    agency_id: int,
    database: DatabaseSession,
) -> TransitAgency:
    """Return an agency or raise a clear validation error."""

    agency = database.get(TransitAgency, agency_id)

    if agency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The selected transit agency was not found",
        )

    return agency


@router.get(
    "",
    response_model=list[IncidentResponse],
)
def list_incidents(
    _user: ReadAuthorizedUser,
    database: DatabaseDependency,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    search: str = Query(default="", max_length=100),
    agency_id: int | None = Query(default=None, gt=0),
) -> list[Incident]:
    """Return a paginated and searchable incident list."""

    statement = (
        select(Incident)
        .options(
            selectinload(Incident.agency),
            selectinload(Incident.notes),
        )
        .order_by(Incident.id.desc())
    )

    cleaned_search = search.strip()

    if cleaned_search:
        search_pattern = f"%{cleaned_search}%"

        statement = statement.where(
            or_(
                Incident.incident_code.ilike(search_pattern),
                Incident.incident_title.ilike(search_pattern),
                Incident.route_number.ilike(search_pattern),
                Incident.category.ilike(search_pattern),
            )
        )

    if agency_id is not None:
        statement = statement.where(Incident.agency_id == agency_id)

    statement = statement.offset((page - 1) * page_size).limit(page_size)

    return list(database.scalars(statement).all())


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def get_incident(
    _user: ReadAuthorizedUser,
    database: DatabaseDependency,
    incident_id: int,
) -> Incident:
    """Return one incident with its agency and notes."""

    incident = database.scalar(incident_with_relationships(incident_id))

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
    _user: WriteAuthorizedUser,
    database: DatabaseDependency,
    data: IncidentCreate,
) -> Incident:
    """Create a municipal-transit incident."""

    require_agency(data.agency_id, database)

    incident = Incident(**data.model_dump())
    database.add(incident)

    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An incident with this incident code already exists",
        ) from None

    return database.scalar(incident_with_relationships(incident.id))


@router.put(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def update_incident(
    _user: WriteAuthorizedUser,
    database: DatabaseDependency,
    incident_id: int,
    data: IncidentUpdate,
) -> Incident:
    """Update all editable fields of an incident."""

    incident = database.get(Incident, incident_id)

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident was not found",
        )

    require_agency(data.agency_id, database)

    for field_name, value in data.model_dump().items():
        setattr(incident, field_name, value)

    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An incident with this incident code already exists",
        ) from None

    return database.scalar(incident_with_relationships(incident_id))


@router.delete(
    "/{incident_id}",
    response_model=DeleteResponse,
)
def delete_incident(
    _user: ModeratorUser,
    database: DatabaseDependency,
    incident_id: int,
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
