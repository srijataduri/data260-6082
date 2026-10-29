"""Transit-agency CRUD routes for DATA 260 HW5 Part 1."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from hw4_backend.database import get_db
from hw4_backend.models import Incident, TransitAgency, User
from hw4_backend.schemas import (
    DeleteAgencyResponse,
    IncidentResponse,
    TransitAgencyCreate,
    TransitAgencyResponse,
    TransitAgencyUpdate,
)
from hw7_backend.auth import require_roles
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DatabaseSession
from sqlalchemy.orm import selectinload

router = APIRouter(
    prefix="/api/hw5/agencies",
    tags=["HW5 transit agencies"],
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


@router.get(
    "",
    response_model=list[TransitAgencyResponse],
)
def list_agencies(
    _user: ReadAuthorizedUser,
    database: DatabaseDependency,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str = Query(default="", max_length=100),
) -> list[TransitAgency]:
    """Return a paginated and searchable agency list."""

    statement = select(TransitAgency).order_by(TransitAgency.id)

    cleaned_search = search.strip()

    if cleaned_search:
        pattern = f"%{cleaned_search}%"

        statement = statement.where(
            or_(
                TransitAgency.agency_name.ilike(pattern),
                TransitAgency.service_area.ilike(pattern),
                TransitAgency.contact_email.ilike(pattern),
            )
        )

    statement = statement.offset((page - 1) * page_size).limit(page_size)

    return list(database.scalars(statement).all())


@router.get(
    "/{agency_id}",
    response_model=TransitAgencyResponse,
)
def get_agency(
    _user: ReadAuthorizedUser,
    database: DatabaseDependency,
    agency_id: int,
) -> TransitAgency:
    """Return one transit agency."""

    agency = database.get(TransitAgency, agency_id)

    if agency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transit agency was not found",
        )

    return agency


@router.get(
    "/{agency_id}/incidents",
    response_model=list[IncidentResponse],
)
def list_agency_incidents(
    _user: ReadAuthorizedUser,
    database: DatabaseDependency,
    agency_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> list[Incident]:
    """Return incidents belonging to one transit agency."""

    agency = database.get(TransitAgency, agency_id)

    if agency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transit agency was not found",
        )

    statement = (
        select(Incident)
        .options(
            selectinload(Incident.agency),
            selectinload(Incident.notes),
        )
        .where(Incident.agency_id == agency_id)
        .order_by(Incident.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return list(database.scalars(statement).all())


@router.post(
    "",
    response_model=TransitAgencyResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_agency(
    _user: WriteAuthorizedUser,
    database: DatabaseDependency,
    data: TransitAgencyCreate,
) -> TransitAgency:
    """Create a transit agency."""

    agency = TransitAgency(**data.model_dump())
    database.add(agency)

    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An agency with this contact email already exists",
        ) from None

    database.refresh(agency)
    return agency


@router.put(
    "/{agency_id}",
    response_model=TransitAgencyResponse,
)
def update_agency(
    _user: WriteAuthorizedUser,
    database: DatabaseDependency,
    agency_id: int,
    data: TransitAgencyUpdate,
) -> TransitAgency:
    """Update a transit agency."""

    agency = database.get(TransitAgency, agency_id)

    if agency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transit agency was not found",
        )

    agency.agency_name = data.agency_name
    agency.service_area = data.service_area
    agency.contact_email = data.contact_email

    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An agency with this contact email already exists",
        ) from None

    database.refresh(agency)
    return agency


@router.delete(
    "/{agency_id}",
    response_model=DeleteAgencyResponse,
)
def delete_agency(
    _user: ModeratorUser,
    database: DatabaseDependency,
    agency_id: int,
) -> DeleteAgencyResponse:
    """Delete an unused agency and protect related incidents."""

    agency = database.get(TransitAgency, agency_id)

    if agency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transit agency was not found",
        )

    related_incident_id = database.scalar(
        select(Incident.id).where(Incident.agency_id == agency_id).limit(1)
    )

    if related_incident_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=("This agency cannot be deleted because it has related incidents"),
        )

    database.delete(agency)
    database.commit()

    return DeleteAgencyResponse(
        deleted=True,
        agency_id=agency_id,
    )
