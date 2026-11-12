"""Personal configuration for DATA 260 Homework 10."""

from __future__ import annotations

import os
from pathlib import Path

SID4 = 6082
PORT_BASE = 10682
PREFIX = "s6082"
SEED = 6082
VERIFY_SEED = 266082
DOMAIN_ID = 2

STUDENT_NAME = "Srija Taduri"
STUDENT_ID = "019166082"
DOMAIN = "Municipal Transit Incidents"
PRIMARY_ENTITY = "Incident"

KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS",
    "127.0.0.1:9092",
)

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

STREAMLIT_HOST = "127.0.0.1"
STREAMLIT_PORT = PORT_BASE

INBOX_TOPIC = f"{PREFIX}_inbox"
TASKS_TOPIC = f"{PREFIX}_tasks"
DRAFTS_TOPIC = f"{PREFIX}_drafts"
FINAL_TOPIC = f"{PREFIX}_final"
EVALUATION_TOPIC = f"{PREFIX}_evaluations"

PLANNER_GROUP = f"{PREFIX}_hw10_planner_group"
WRITER_GROUP = f"{PREFIX}_hw10_writer_group"
REVIEWER_GROUP = f"{PREFIX}_hw10_reviewer_group"

DATA_DIRECTORY = Path("data/hw10")
REPORT_DIRECTORY = Path("reports/hw10")
RAW_DIRECTORY = REPORT_DIRECTORY / "raw"

TRACE_FILE = DATA_DIRECTORY / "trace_spans.jsonl"
REQUEST_METRICS_FILE = DATA_DIRECTORY / "request_metrics.jsonl"
PIPELINE_EVALUATION_FILE = RAW_DIRECTORY / "part2" / "pipeline_evaluation.json"
JUDGE_VALIDATION_FILE = RAW_DIRECTORY / "part3" / "judge_validation.json"
LATENCY_RESULT_FILE = RAW_DIRECTORY / "part4" / "latency_experiment.json"

EVAL_CASES_FILE = DATA_DIRECTORY / "eval_cases.json"
HUMAN_LABELS_FILE = DATA_DIRECTORY / "human_labels.csv"

JUDGE_MIN_SCORE = 1
JUDGE_MAX_SCORE = 5
JUDGE_TIMEOUT_SECONDS = 120.0
PIPELINE_TIMEOUT_SECONDS = 300.0

JUDGE_REPEAT_RUNS = 3
JUDGE_CASE_COUNT = 20
LATENCY_REQUEST_COUNT = 50
SUMMARY_WINDOW_HOURS = 24

SEMANTIC_THRESHOLD = 0.85
