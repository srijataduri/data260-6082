"""Configuration values for the DATA 260 HW6 backend."""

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

MESSAGE_COLLECTION = os.getenv(
    "MESSAGE_COLLECTION",
    "messages",
)

SUMMARY_COLLECTION = os.getenv(
    "SUMMARY_COLLECTION",
    "summaries",
)

EPISODE_COLLECTION = os.getenv(
    "EPISODE_COLLECTION",
    "episodes",
)

MONGODB_TIMEOUT_MS = int(
    os.getenv("MONGODB_TIMEOUT_MS", "5000")
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:8b",
)

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)

SHORT_TERM_N = int(
    os.getenv("SHORT_TERM_N", "8")
)

SUMMARIZE_EVERY_USER_MSGS = int(
    os.getenv("SUMMARIZE_EVERY_USER_MSGS", "4")
)

EPISODIC_TOP_K = int(
    os.getenv("EPISODIC_TOP_K", "3")
)

MAX_EPISODES_PER_MESSAGE = int(
    os.getenv("MAX_EPISODES_PER_MESSAGE", "3")
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2",
)