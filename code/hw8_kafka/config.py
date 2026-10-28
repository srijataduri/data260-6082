"""Personal Kafka configuration for DATA 260 Homework 8."""

from __future__ import annotations

import os

SID4 = 6082
PORT_BASE = 8682
PREFIX = "s6082"
SEED = 6082
VERIFY_SEED = 266082
DOMAIN_ID = 2

KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS",
    "localhost:9092",
)

ENTITY_REQUEST_TOPIC = f"{PREFIX}_entity_requests"
ENTITY_RESPONSE_TOPIC = f"{PREFIX}_entity_responses"

INBOX_TOPIC = f"{PREFIX}_inbox"
TASKS_TOPIC = f"{PREFIX}_tasks"
DRAFTS_TOPIC = f"{PREFIX}_drafts"
FINAL_TOPIC = f"{PREFIX}_final"
DEAD_LETTER_TOPIC = f"{PREFIX}_dead_letter"

ENTITY_WORKER_GROUP = f"{PREFIX}_entity_worker_group"
API_RESPONSE_GROUP = f"{PREFIX}_api_response_group"
