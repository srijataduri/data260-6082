"""MongoDB connection and collection validation for HW6."""

from __future__ import annotations

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from hw6_backend.config import (
    INCIDENT_COLLECTION,
    MONGODB_DATABASE,
    MONGODB_TIMEOUT_MS,
    MONGODB_URI,
)


mongo_client: MongoClient = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=MONGODB_TIMEOUT_MS,
    tz_aware=True,
)

mongo_database: Database = mongo_client[MONGODB_DATABASE]


INCIDENT_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "incident_title",
            "status",
            "category",
            "occurred_at",
            "created_at",
            "updated_at",
        ],
        "properties": {
            "incident_title": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 100,
                "description": (
                    "Required incident title with at most "
                    "100 characters."
                ),
            },
            "description": {
                "bsonType": ["string", "null"],
                "maxLength": 2000,
                "description": (
                    "Optional incident description."
                ),
            },
            "status": {
                "bsonType": "string",
                "enum": [
                    "Reported",
                    "Under Review",
                    "Resolved",
                    "Closed",
                ],
            },
            "category": {
                "bsonType": "string",
                "enum": [
                    "Service Delay",
                    "Vehicle Breakdown",
                    "Traffic Collision",
                    "Safety Incident",
                ],
            },
            "occurred_at": {
                "bsonType": "date",
            },
            "created_at": {
                "bsonType": "date",
            },
            "updated_at": {
                "bsonType": "date",
            },
        },
        "additionalProperties": True,
    }
}


def ensure_incident_collection() -> Collection:
    """Create or update the validated incident collection."""

    mongo_client.admin.command("ping")

    collection_names = mongo_database.list_collection_names()

    if INCIDENT_COLLECTION not in collection_names:
        mongo_database.create_collection(
            INCIDENT_COLLECTION,
            validator=INCIDENT_VALIDATOR,
            validationLevel="strict",
            validationAction="error",
        )
    else:
        mongo_database.command(
            {
                "collMod": INCIDENT_COLLECTION,
                "validator": INCIDENT_VALIDATOR,
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )

    collection = mongo_database[INCIDENT_COLLECTION]

    collection.create_index(
        [("status", 1), ("category", 1)],
        name="idx_status_category",
    )

    collection.create_index(
        [("occurred_at", -1)],
        name="idx_occurred_at",
    )

    return collection


def get_incident_collection() -> Collection:
    """Return the HW6 incident collection."""

    return mongo_database[INCIDENT_COLLECTION]


def close_mongo_connection() -> None:
    """Close the shared MongoDB client."""

    mongo_client.close()