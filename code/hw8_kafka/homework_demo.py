"""Required Homework 8 Part 1 demonstration."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

import requests

API_URL = "http://127.0.0.1:8682/api/hw8/incidents"
OUTPUT_PATH = Path("reports/hw08/raw/part1/homework_demo_result.json")


def send_request(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Send one incident operation to FastAPI."""

    print(
        "[DEMO] HTTP REQUEST "
        + json.dumps(
            payload,
            sort_keys=True,
        )
    )

    response = requests.post(
        API_URL,
        json=payload,
        timeout=30,
    )
    response.raise_for_status()

    result = response.json()

    print(
        "[DEMO] HTTP RESPONSE "
        + json.dumps(
            result,
            sort_keys=True,
        )
    )

    return result


def main() -> None:
    """Run CREATE followed by GET."""

    correlation_id = str(uuid.uuid4())

    print("HOMEWORK 8 PART 1: KAFKA REQUEST/RESPONSE")
    print("=" * 68)
    print("Student: Srija Taduri")
    print("SID4: 6082")
    print("Request topic: s6082_entity_requests")
    print("Response topic: s6082_entity_responses")
    print(f"Correlation ID: {correlation_id}")
    print()

    create_payload = {
        "correlation_id": correlation_id,
        "operation": "CREATE_INCIDENT",
        "data": {
            "incident_title": ("Route 22 Downtown Service Delay"),
            "category": "Service Delay",
            "route_number": "22",
            "description": (
                "Road construction caused a major delay near downtown San Jose."
            ),
            "affected_vehicle_count": 2,
        },
    }

    print("1. CREATE_INCIDENT")
    create_response = send_request(create_payload)

    assert create_response["success"] is True
    assert create_response["correlation_id"] == correlation_id

    entity_id = create_response["entity_id"]

    print(f"[DEMO] Generated entity_id: {entity_id}")
    print()

    get_payload = {
        "correlation_id": correlation_id,
        "operation": "GET_INCIDENT",
        "data": {
            "entity_id": entity_id,
        },
    }

    print("2. GET_INCIDENT")
    get_response = send_request(get_payload)

    assert get_response["success"] is True
    assert get_response["correlation_id"] == correlation_id
    assert get_response["entity"]["entity_id"] == entity_id

    result = {
        "student": "Srija Taduri",
        "sid4": 6082,
        "request_topic": ("s6082_entity_requests"),
        "response_topic": ("s6082_entity_responses"),
        "correlation_id": correlation_id,
        "create_response": create_response,
        "get_response": get_response,
        "correlation_id_preserved": True,
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    OUTPUT_PATH.write_text(json.dumps(result, indent=2) + "\n")

    print()
    print("=" * 68)
    print("PASS: CREATE_INCIDENT")
    print("PASS: GET_INCIDENT")
    print("PASS: GENERATED UUID RETURNED")
    print("PASS: CORRELATION ID PRESERVED")
    print(f"Retrieved entity: {json.dumps(get_response['entity'])}")
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
