"""Personal configuration for DATA 260 Homework 9."""

from __future__ import annotations

import os
from pathlib import Path

SID4 = 6082
PORT_BASE = 9682
PREFIX = "s6082"
SEED = 6082
VERIFY_SEED = 266082
DOMAIN_ID = 2

STUDENT_NAME = "Srija Taduri"
STUDENT_ID = "019166082"
DOMAIN = "Municipal Transit Incidents"
PRIMARY_ENTITY = "Incident"

REDIS_HOST = os.getenv(
    "REDIS_HOST",
    "127.0.0.1",
)
REDIS_PORT = int(
    os.getenv(
        "REDIS_PORT",
        "6379",
    )
)
REDIS_DB = int(
    os.getenv(
        "REDIS_DB",
        "0",
    )
)

REDIS_URL = os.getenv(
    "REDIS_URL",
    f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}",
)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/chat",
)
OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:8b",
)

MODEL_TEMPERATURE = 0.0
MODEL_CONTEXT_SIZE = 4096
EXTENDED_THINKING = False

DATA_DIRECTORY = Path("data/hw09")
DATABASE_PATH = DATA_DIRECTORY / f"{PREFIX}_hw9.db"

INCIDENT_VIEW_KEY_PREFIX = f"{PREFIX}:views:incident:"
SEMANTIC_INDEX_NAME = f"{PREFIX}:semantic:index"
SEMANTIC_DOCUMENT_PREFIX = f"{PREFIX}:semantic:document:"
DATA_VERSION_KEY_PREFIX = f"{PREFIX}:data_version:"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

DEFAULT_SIMILARITY_THRESHOLD = 0.85
VIEW_SYNC_INTERVAL = 10

THRESHOLDS = (
    0.75,
    0.80,
    0.85,
    0.90,
    0.95,
)
