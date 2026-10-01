"""MCP server for the DATA 260 municipal-transit domain."""

from __future__ import annotations

import logging
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP
from sqlalchemy import func, or_, select

from hw4_backend.database import db_session_basede26
from hw4_backend.models import Incident, TransitAgency


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stderr,
)

logger = logging.getLogger(__name__)

mcp = FastMCP("s6082_rel")


def success(data: Any) -> dict[str, Any]:
    """Return the standard successful tool envelope."""

    return {
        "ok": True,
        "data": data,
        "error": None,
    }


def failure(message: str) -> dict[str, Any]:
    """Return the standard unsuccessful tool envelope."""

    return {
        "ok": False,
        "data": {},
        "error": message,
    }


def incident_to_dict(
    incident: Incident,
    agency: TransitAgency | None,
) -> dict[str, Any]:
    """Convert an incident and its agency into serializable data."""

    return {
        "id": incident.id,
        "incident_code": incident.incident_code,
        "incident_title": incident.incident_title,
        "route_number": incident.route_number,
        "submitter_email": incident.submitter_email,
        "description": incident.description,
        "category": incident.category,
        "affected_vehicle_count": (
            incident.affected_vehicle_count
        ),
        "agency_id": incident.agency_id,
        "agency": (
            {
                "id": agency.id,
                "agency_name": agency.agency_name,
                "service_area": agency.service_area,
                "contact_email": agency.contact_email,
            }
            if agency is not None
            else None
        ),
        "created_at": (
            incident.created_at.isoformat()
            if incident.created_at
            else None
        ),
        "updated_at": (
            incident.updated_at.isoformat()
            if incident.updated_at
            else None
        ),
    }


@mcp.tool()
def search_incidents(
    query: str,
    limit: int = 10,
) -> dict[str, Any]:
    """Search incidents by code, title, route, description, or category."""

    cleaned_query = query.strip()

    if not cleaned_query:
        return failure("query must not be empty")

    if limit < 1 or limit > 50:
        return failure("limit must be between 1 and 50")

    search_pattern = f"%{cleaned_query}%"

    try:
        with db_session_basede26() as database:
            statement = (
                select(Incident, TransitAgency)
                .outerjoin(
                    TransitAgency,
                    Incident.agency_id == TransitAgency.id,
                )
                .where(
                    or_(
                        Incident.incident_code.ilike(
                            search_pattern
                        ),
                        Incident.incident_title.ilike(
                            search_pattern
                        ),
                        Incident.route_number.ilike(
                            search_pattern
                        ),
                        Incident.description.ilike(
                            search_pattern
                        ),
                        Incident.category.ilike(
                            search_pattern
                        ),
                        TransitAgency.agency_name.ilike(
                            search_pattern
                        ),
                    )
                )
                .order_by(Incident.id)
                .limit(limit)
            )

            rows = database.execute(statement).all()

            incidents = [
                incident_to_dict(incident, agency)
                for incident, agency in rows
            ]

            logger.info(
                "Incident search completed: query=%s count=%s",
                cleaned_query,
                len(incidents),
            )

            return success(
                {
                    "query": cleaned_query,
                    "count": len(incidents),
                    "incidents": incidents,
                }
            )
    except Exception as exc:
        logger.exception("Incident search failed")
        return failure(f"Unable to search incidents: {exc}")


@mcp.tool()
def incident_detail(
    incident_id: int,
) -> dict[str, Any]:
    """Return complete information for one incident."""

    if incident_id < 1:
        return failure("incident_id must be a positive integer")

    try:
        with db_session_basede26() as database:
            statement = (
                select(Incident, TransitAgency)
                .outerjoin(
                    TransitAgency,
                    Incident.agency_id == TransitAgency.id,
                )
                .where(Incident.id == incident_id)
            )

            row = database.execute(statement).first()

            if row is None:
                return failure(
                    f"Incident {incident_id} was not found"
                )

            incident, agency = row

            logger.info(
                "Incident detail retrieved: incident_id=%s",
                incident_id,
            )

            return success(
                incident_to_dict(incident, agency)
            )
    except Exception as exc:
        logger.exception("Incident detail lookup failed")
        return failure(
            f"Unable to retrieve incident: {exc}"
        )


@mcp.tool()
def aggregate_incidents(
    group_by: str = "category",
) -> dict[str, Any]:
    """Count incidents by category or transit agency."""

    normalized_group = group_by.strip().lower()

    if normalized_group not in {"category", "agency"}:
        return failure(
            "group_by must be either 'category' or 'agency'"
        )

    try:
        with db_session_basede26() as database:
            if normalized_group == "category":
                statement = (
                    select(
                        Incident.category.label("group"),
                        func.count(Incident.id).label("count"),
                        func.sum(
                            Incident.affected_vehicle_count
                        ).label("affected_vehicles"),
                    )
                    .group_by(Incident.category)
                    .order_by(
                        func.count(Incident.id).desc()
                    )
                )
            else:
                statement = (
                    select(
                        TransitAgency.agency_name.label(
                            "group"
                        ),
                        func.count(Incident.id).label(
                            "count"
                        ),
                        func.sum(
                            Incident.affected_vehicle_count
                        ).label("affected_vehicles"),
                    )
                    .select_from(TransitAgency)
                    .outerjoin(
                        Incident,
                        Incident.agency_id
                        == TransitAgency.id,
                    )
                    .group_by(
                        TransitAgency.id,
                        TransitAgency.agency_name,
                    )
                    .order_by(
                        func.count(Incident.id).desc()
                    )
                )

            rows = database.execute(statement).all()

            groups = [
                {
                    "group": row.group,
                    "incident_count": int(row.count or 0),
                    "affected_vehicle_count": int(
                        row.affected_vehicles or 0
                    ),
                }
                for row in rows
            ]

            total_incidents = database.scalar(
                select(func.count())
                .select_from(Incident)
            )

            logger.info(
                "Incident aggregation completed: group_by=%s",
                normalized_group,
            )

            return success(
                {
                    "group_by": normalized_group,
                    "total_incidents": int(
                        total_incidents or 0
                    ),
                    "groups": groups,
                }
            )
    except Exception as exc:
        logger.exception("Incident aggregation failed")
        return failure(
            f"Unable to aggregate incidents: {exc}"
        )


if __name__ == "__main__":
    mcp.run(transport="stdio")