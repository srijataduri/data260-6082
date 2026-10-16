"""MongoDB connection and collection validation for HW6."""

from __future__ import annotations

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from hw6_backend.config import (
    EPISODE_COLLECTION,
    INCIDENT_COLLECTION,
    MESSAGE_COLLECTION,
    MONGODB_DATABASE,
    MONGODB_TIMEOUT_MS,
    MONGODB_URI,
    SUMMARY_COLLECTION,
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


MESSAGE_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "user_id",
            "session_id",
            "role",
            "content",
            "created_at",
        ],
        "properties": {
            "user_id": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 100,
            },
            "session_id": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 100,
            },
            "role": {
                "bsonType": "string",
                "enum": [
                    "user",
                    "assistant",
                ],
            },
            "content": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 10000,
            },
            "created_at": {
                "bsonType": "date",
            },
        },
        "additionalProperties": True,
    }
}


SUMMARY_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "user_id",
            "session_id",
            "scope",
            "text",
            "created_at",
        ],
        "properties": {
            "user_id": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 100,
            },
            "session_id": {
                "bsonType": [
                    "string",
                    "null",
                ],
            },
            "scope": {
                "bsonType": "string",
                "enum": [
                    "session",
                    "user",
                ],
            },
            "text": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 10000,
            },
            "created_at": {
                "bsonType": "date",
            },
        },
        "additionalProperties": True,
    }
}


EPISODE_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "user_id",
            "session_id",
            "fact",
            "importance",
            "embedding",
            "created_at",
        ],
        "properties": {
            "user_id": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 100,
            },
            "session_id": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 100,
            },
            "fact": {
                "bsonType": "string",
                "minLength": 1,
                "maxLength": 500,
            },
            "importance": {
                "bsonType": [
                    "double",
                    "int",
                    "long",
                    "decimal",
                ],
                "minimum": 0,
                "maximum": 1,
            },
            "embedding": {
                "bsonType": "array",
                "minItems": 1,
                "items": {
                    "bsonType": "double",
                },
            },
            "created_at": {
                "bsonType": "date",
            },
        },
        "additionalProperties": True,
    }
}


def ensure_validated_collection(
    collection_name: str,
    validator: dict,
) -> Collection:
    """Create or update one validated MongoDB collection."""

    collection_names = mongo_database.list_collection_names()

    if collection_name not in collection_names:
        mongo_database.create_collection(
            collection_name,
            validator=validator,
            validationLevel="strict",
            validationAction="error",
        )
    else:
        mongo_database.command(
            {
                "collMod": collection_name,
                "validator": validator,
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )

    return mongo_database[collection_name]


def ensure_incident_collection() -> Collection:
    """Create or update the validated incident collection."""

    mongo_client.admin.command("ping")

    collection = ensure_validated_collection(
        INCIDENT_COLLECTION,
        INCIDENT_VALIDATOR,
    )

    collection.create_index(
        [
            ("status", 1),
            ("category", 1),
        ],
        name="idx_status_category",
    )

    collection.create_index(
        [
            ("occurred_at", -1),
        ],
        name="idx_occurred_at",
    )

    return collection


def ensure_memory_collections() -> dict[str, Collection]:
    """Create and index the three Part 2 memory collections."""

    mongo_client.admin.command("ping")

    messages = ensure_validated_collection(
        MESSAGE_COLLECTION,
        MESSAGE_VALIDATOR,
    )

    summaries = ensure_validated_collection(
        SUMMARY_COLLECTION,
        SUMMARY_VALIDATOR,
    )

    episodes = ensure_validated_collection(
        EPISODE_COLLECTION,
        EPISODE_VALIDATOR,
    )

    messages.create_index(
        [
            ("user_id", 1),
            ("session_id", 1),
            ("created_at", -1),
        ],
        name="idx_message_session_time",
    )

    summaries.create_index(
        [
            ("user_id", 1),
            ("session_id", 1),
            ("scope", 1),
            ("created_at", -1),
        ],
        name="idx_summary_scope_time",
    )

    episodes.create_index(
        [
            ("user_id", 1),
            ("created_at", -1),
        ],
        name="idx_episode_user_time",
    )

    return {
        "messages": messages,
        "summaries": summaries,
        "episodes": episodes,
    }


def get_incident_collection() -> Collection:
    """Return the HW6 incident collection."""

    return mongo_database[INCIDENT_COLLECTION]


def get_message_collection() -> Collection:
    """Return the Part 2 message collection."""

    return mongo_database[MESSAGE_COLLECTION]


def get_summary_collection() -> Collection:
    """Return the Part 2 summary collection."""

    return mongo_database[SUMMARY_COLLECTION]


def get_episode_collection() -> Collection:
    """Return the Part 2 episodic-memory collection."""

    return mongo_database[EPISODE_COLLECTION]


def close_mongo_connection() -> None:
    """Close the shared MongoDB client."""

    mongo_client.close()