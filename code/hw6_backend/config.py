"""Configuration values for the DATA 260 HW6 MongoDB backend."""

from __future__ import annotations

import os


MONGODB_URI = os.getenv(
    "MONGODB_URI",
    "mongodb://localhost:27017",
)

MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE",
    "s6082_doc",
)

INCIDENT_COLLECTION = os.getenv(
    "INCIDENT_COLLECTION",
    "incident_documents",
)

MONGODB_TIMEOUT_MS = int(
    os.getenv("MONGODB_TIMEOUT_MS", "5000")
)