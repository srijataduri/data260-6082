"""MongoDB CRUD API for HW6 municipal-transit incident documents."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query, status
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from hw6_backend.database import get_incident_collection
from hw6_backend.schemas import (
    DeleteIncidentResponse,
    IncidentCategory,
    IncidentCreate,
    IncidentResponse,
    IncidentStatus,
    IncidentUpdate,
)


router = APIRouter(
    prefix="/api/hw6/incidents",
    tags=["HW6 MongoDB incidents"],
)


def serialize_incident(document: dict[str, Any]) -> dict[str, Any]:
    """Convert a MongoDB document into an API response object."""

    return {
        "id": str(document["_id"]),
        "incident_title": document["incident_title"],
        "description": document.get("description"),
        "status": document["status"],
        "category": document["category"],
        "occurred_at": document["occurred_at"],
        "created_at": document["created_at"],
        "updated_at": document["updated_at"],
    }


def parse_object_id(incident_id: str) -> ObjectId:
    """Validate and convert an incident ID."""

    if not ObjectId.is_valid(incident_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MongoDB incident ID",
        )

    return ObjectId(incident_id)


def database_error(error: PyMongoError) -> HTTPException:
    """Return a controlled database-unavailable response."""

    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"MongoDB operation failed: {error}",
    )


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(
    incident: IncidentCreate,
) -> dict[str, Any]:
    """Create one municipal-transit incident document."""

    collection = get_incident_collection()
    now = datetime.now(timezone.utc)

    document = incident.model_dump()

    document["status"] = incident.status.value
    document["category"] = incident.category.value
    document["created_at"] = now
    document["updated_at"] = now

    try:
        result = collection.insert_one(document)
        created = collection.find_one(
            {"_id": result.inserted_id}
        )

    except PyMongoError as error:
        raise database_error(error) from error

    if created is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Incident was created but could not be retrieved",
        )

    return serialize_incident(created)


@router.get(
    "",
    response_model=list[IncidentResponse],
)
def list_incidents(
    incident_status: IncidentStatus | None = Query(
        default=None,
        alias="status",
    ),
    category: IncidentCategory | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[dict[str, Any]]:
    """List incident documents with optional filters."""

    collection = get_incident_collection()
    filters: dict[str, Any] = {}

    if incident_status is not None:
        filters["status"] = incident_status.value

    if category is not None:
        filters["category"] = category.value

    try:
        cursor = (
            collection
            .find(filters)
            .sort("occurred_at", -1)
            .limit(limit)
        )

        return [
            serialize_incident(document)
            for document in cursor
        ]

    except PyMongoError as error:
        raise database_error(error) from error


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def get_incident(
    incident_id: str,
) -> dict[str, Any]:
    """Retrieve one incident document by MongoDB ID."""

    object_id = parse_object_id(incident_id)
    collection = get_incident_collection()

    try:
        document = collection.find_one({"_id": object_id})

    except PyMongoError as error:
        raise database_error(error) from error

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident document not found",
        )

    return serialize_incident(document)


@router.put(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def update_incident(
    incident_id: str,
    incident: IncidentUpdate,
) -> dict[str, Any]:
    """Update selected fields in one incident document."""

    object_id = parse_object_id(incident_id)
    collection = get_incident_collection()

    changes = incident.model_dump(
        exclude_unset=True,
        exclude_none=False,
    )

    if "status" in changes and changes["status"] is not None:
        changes["status"] = changes["status"].value

    if "category" in changes and changes["category"] is not None:
        changes["category"] = changes["category"].value

    changes["updated_at"] = datetime.now(timezone.utc)

    try:
        updated = collection.find_one_and_update(
            {"_id": object_id},
            {"$set": changes},
            return_document=ReturnDocument.AFTER,
        )

    except PyMongoError as error:
        raise database_error(error) from error

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident document not found",
        )

    return serialize_incident(updated)


@router.delete(
    "/{incident_id}",
    response_model=DeleteIncidentResponse,
)
def delete_incident(
    incident_id: str,
) -> dict[str, Any]:
    """Delete one incident document by MongoDB ID."""

    object_id = parse_object_id(incident_id)
    collection = get_incident_collection()

    try:
        deleted = collection.find_one_and_delete(
            {"_id": object_id}
        )

    except PyMongoError as error:
        raise database_error(error) from error

    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident document not found",
        )

    return {
        "ok": True,
        "deleted_id": incident_id,
        "message": "Incident document deleted successfully",
    }