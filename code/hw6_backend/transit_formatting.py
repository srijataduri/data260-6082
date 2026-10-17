"""Transit response formatting that follows AGENT.md."""

from __future__ import annotations

from typing import Any


def build_transit_update(
    route: str,
    category: str,
    status: str,
    *,
    live_data_available: bool = False,
) -> dict[str, Any]:
    """Build one concise, structured transit update."""

    cleaned_route = route.strip()
    cleaned_category = category.strip()
    cleaned_status = status.strip()

    if not cleaned_route:
        raise ValueError(
            "route cannot be blank"
        )

    if not cleaned_category:
        raise ValueError(
            "category cannot be blank"
        )

    if not cleaned_status:
        raise ValueError(
            "status cannot be blank"
        )

    if live_data_available:
        data_notice = (
            "Status is based on supplied live data."
        )
    else:
        data_notice = (
            "Live transit data was not supplied."
        )

    return {
        "route": cleaned_route,
        "category": cleaned_category,
        "status": cleaned_status,
        "live_data_available": (
            live_data_available
        ),
        "data_notice": data_notice,
        "display_text": (
            f"{cleaned_route} | "
            f"{cleaned_category} | "
            f"{cleaned_status}"
        ),
    }