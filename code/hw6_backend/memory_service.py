"""Short-term, long-term, and episodic memory logic for HW6."""

from __future__ import annotations

import json
import math
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bson import ObjectId
from sentence_transformers import SentenceTransformer

from hw6_backend.config import (
    EMBEDDING_MODEL,
    EPISODIC_TOP_K,
    MAX_EPISODES_PER_MESSAGE,
    SHORT_TERM_N,
    SUMMARIZE_EVERY_USER_MSGS,
)
from hw6_backend.database import (
    get_episode_collection,
    get_message_collection,
    get_summary_collection,
)
from hw6_backend.file_memory import (
    build_file_memory_system_prompt,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from src.model_client import ModelClient


SYSTEM_PRIMER = (
    "You are a municipal-transit incident assistant. "
    "Answer clearly and concisely. Use the supplied memory when "
    "it is relevant. Do not invent personal facts, incident data, "
    "or prior conversation details."
)

_embedding_model: SentenceTransformer | None = None


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


def create_session_id() -> str:
    """Create a unique session identifier."""

    return f"session-{uuid.uuid4().hex[:12]}"


def get_embedding_model() -> SentenceTransformer:
    """Load and cache the sentence-transformer model."""

    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(
            EMBEDDING_MODEL
        )

    return _embedding_model


def create_embedding(text: str) -> list[float]:
    """Create a normalized floating-point embedding."""

    model = get_embedding_model()

    vector = model.encode(
        text,
        normalize_embeddings=True,
    )

    return [
        float(value)
        for value in vector.tolist()
    ]


def cosine_similarity(
    first: list[float],
    second: list[float],
) -> float:
    """Calculate cosine similarity between two vectors."""

    if not first or not second:
        return 0.0

    if len(first) != len(second):
        return 0.0

    dot_product = sum(
        left * right
        for left, right in zip(first, second)
    )

    first_norm = math.sqrt(
        sum(value * value for value in first)
    )

    second_norm = math.sqrt(
        sum(value * value for value in second)
    )

    if first_norm == 0 or second_norm == 0:
        return 0.0

    return dot_product / (first_norm * second_norm)


def save_message(
    user_id: str,
    session_id: str,
    role: str,
    content: str,
) -> ObjectId:
    """Save one user or assistant message."""

    result = get_message_collection().insert_one(
        {
            "user_id": user_id,
            "session_id": session_id,
            "role": role,
            "content": content,
            "created_at": utc_now(),
        }
    )

    return result.inserted_id


def load_short_term_messages(
    user_id: str,
    session_id: str,
    *,
    limit: int = SHORT_TERM_N,
    exclude_message_id: ObjectId | None = None,
) -> list[dict[str, Any]]:
    """Load the most recent session messages in time order."""

    query: dict[str, Any] = {
        "user_id": user_id,
        "session_id": session_id,
    }

    if exclude_message_id is not None:
        query["_id"] = {
            "$ne": exclude_message_id,
        }

    documents = list(
        get_message_collection()
        .find(query)
        .sort("created_at", -1)
        .limit(limit)
    )

    documents.reverse()

    return documents


def get_latest_session_summary(
    user_id: str,
    session_id: str,
) -> dict[str, Any] | None:
    """Load the newest summary for one session."""

    return get_summary_collection().find_one(
        {
            "user_id": user_id,
            "session_id": session_id,
            "scope": "session",
        },
        sort=[("created_at", -1)],
    )


def get_latest_lifetime_summary(
    user_id: str,
) -> dict[str, Any] | None:
    """Load the newest lifetime summary for one user."""

    return get_summary_collection().find_one(
        {
            "user_id": user_id,
            "session_id": None,
            "scope": "user",
        },
        sort=[("created_at", -1)],
    )


def clean_json_text(text: str) -> str:
    """Remove Markdown fences from a model JSON response."""

    cleaned = text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )

    cleaned = re.sub(
        r"\s*```$",
        "",
        cleaned,
    )

    return cleaned.strip()


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object returned by the model."""

    cleaned = clean_json_text(text)

    try:
        result = json.loads(cleaned)

        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start != -1 and end > start:
        try:
            result = json.loads(
                cleaned[start:end + 1]
            )

            if isinstance(result, dict):
                return result
        except json.JSONDecodeError:
            pass

    return {}


def extract_episode_candidates(
    message: str,
    model_client: ModelClient,
) -> list[dict[str, Any]]:
    """Extract up to three durable facts from a user message."""

    response = model_client.complete(
        [
            {
                "role": "system",
                "content": (
                    "Extract durable user or transit-related facts "
                    "that may help in a future conversation. Return "
                    "only JSON with key facts. facts must be an array "
                    "of objects containing fact and importance. "
                    "importance must be between 0 and 1. Return at "
                    "most three facts. If no durable fact exists, "
                    "return an empty facts array."
                ),
            },
            {
                "role": "user",
                "content": message,
            },
        ],
        temperature=0.0,
        json_format=True,
    )

    parsed = parse_json_object(
        response["content"]
    )

    raw_facts = parsed.get("facts", [])

    if not isinstance(raw_facts, list):
        return []

    candidates: list[dict[str, Any]] = []

    for item in raw_facts:
        if not isinstance(item, dict):
            continue

        fact = " ".join(
            str(item.get("fact", "")).split()
        )

        if not fact:
            continue

        try:
            importance = float(
                item.get("importance", 0.5)
            )
        except (TypeError, ValueError):
            importance = 0.5

        importance = min(
            1.0,
            max(0.0, importance),
        )

        candidates.append(
            {
                "fact": fact[:500],
                "importance": importance,
            }
        )

        if len(candidates) >= MAX_EPISODES_PER_MESSAGE:
            break

    return candidates


def store_episode_candidates(
    user_id: str,
    session_id: str,
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Embed and store extracted episodic facts."""

    stored: list[dict[str, Any]] = []

    for candidate in candidates:
        document = {
            "user_id": user_id,
            "session_id": session_id,
            "fact": candidate["fact"],
            "importance": float(
                candidate["importance"]
            ),
            "embedding": create_embedding(
                candidate["fact"]
            ),
            "created_at": utc_now(),
        }

        result = get_episode_collection().insert_one(
            document
        )

        document["_id"] = result.inserted_id
        stored.append(document)

    return stored


def retrieve_relevant_episodes(
    user_id: str,
    message: str,
    *,
    top_k: int = EPISODIC_TOP_K,
) -> list[dict[str, Any]]:
    """Retrieve episodic facts using cosine similarity."""

    query_embedding = create_embedding(message)

    documents = list(
        get_episode_collection()
        .find({"user_id": user_id})
        .sort("created_at", -1)
        .limit(200)
    )

    scored: list[dict[str, Any]] = []

    for document in documents:
        similarity = cosine_similarity(
            query_embedding,
            document.get("embedding", []),
        )

        scored.append(
            {
                **document,
                "similarity": round(
                    similarity,
                    6,
                ),
            }
        )

    scored.sort(
        key=lambda item: (
            item["similarity"],
            item["importance"],
            item["created_at"],
        ),
        reverse=True,
    )

    return scored[:top_k]


def format_messages(
    messages: list[dict[str, Any]],
) -> str:
    """Convert stored messages into readable prompt text."""

    if not messages:
        return "No previous session messages."

    return "\n".join(
        (
            f"{message['role'].title()}: "
            f"{message['content']}"
        )
        for message in messages
    )


def format_episodes(
    episodes: list[dict[str, Any]],
) -> str:
    """Convert retrieved episodes into prompt bullets."""

    if not episodes:
        return "No relevant episodic facts."

    return "\n".join(
        f"- {episode['fact']}"
        for episode in episodes
    )


def build_agent_messages(
    current_message: str,
    short_term_messages: list[dict[str, Any]],
    session_summary: dict[str, Any] | None,
    lifetime_summary: dict[str, Any] | None,
    episodes: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Assemble the model prompt from all memory types."""

    memory_context = (
        "Lifetime summary:\n"
        f"{(
            lifetime_summary['text']
            if lifetime_summary
            else 'No lifetime summary.'
        )}\n\n"
        "Current session summary:\n"
        f"{(
            session_summary['text']
            if session_summary
            else 'No session summary.'
        )}\n\n"
        "Relevant episodic facts:\n"
        f"{format_episodes(episodes)}\n\n"
        "Recent session messages:\n"
        f"{format_messages(short_term_messages)}"
    )

    return [
        {
            "role": "system",
            "content": (
                build_file_memory_system_prompt(
                    SYSTEM_PRIMER
                )
            ),
        },
        {
            "role": "system",
            "content": memory_context,
        },
        {
            "role": "user",
            "content": current_message,
        },
    ]


def generate_session_summary(
    user_id: str,
    session_id: str,
    model_client: ModelClient,
) -> dict[str, Any]:
    """Generate and store a concise session summary."""

    messages = list(
        get_message_collection()
        .find(
            {
                "user_id": user_id,
                "session_id": session_id,
            }
        )
        .sort("created_at", 1)
        .limit(40)
    )

    conversation = format_messages(messages)

    response = model_client.complete(
        [
            {
                "role": "system",
                "content": (
                    "Summarize the conversation into concise "
                    "bullet points. Preserve user preferences, "
                    "transit details, decisions, and unresolved "
                    "questions. Do not invent facts."
                ),
            },
            {
                "role": "user",
                "content": conversation,
            },
        ],
        temperature=0.0,
    )

    text = response["content"].strip()

    if not text:
        text = "No durable session information was identified."

    document = {
        "user_id": user_id,
        "session_id": session_id,
        "scope": "session",
        "text": text[:10000],
        "created_at": utc_now(),
    }

    result = get_summary_collection().insert_one(
        document
    )

    document["_id"] = result.inserted_id

    return document


def refresh_lifetime_summary(
    user_id: str,
    model_client: ModelClient,
) -> dict[str, Any] | None:
    """Condense recent session summaries into lifetime memory."""

    session_summaries = list(
        get_summary_collection()
        .find(
            {
                "user_id": user_id,
                "scope": "session",
            }
        )
        .sort("created_at", -1)
        .limit(10)
    )

    if len(session_summaries) < 2:
        return None

    summary_text = "\n\n".join(
        summary["text"]
        for summary in reversed(
            session_summaries
        )
    )

    response = model_client.complete(
        [
            {
                "role": "system",
                "content": (
                    "Create a concise lifetime user summary from "
                    "the supplied session summaries. Preserve "
                    "stable preferences and important recurring "
                    "facts. Resolve repetition without inventing "
                    "information."
                ),
            },
            {
                "role": "user",
                "content": summary_text,
            },
        ],
        temperature=0.0,
    )

    text = response["content"].strip()

    if not text:
        return None

    document = {
        "user_id": user_id,
        "session_id": None,
        "scope": "user",
        "text": text[:10000],
        "created_at": utc_now(),
    }

    result = get_summary_collection().insert_one(
        document
    )

    document["_id"] = result.inserted_id

    return document


def maybe_update_summaries(
    user_id: str,
    session_id: str,
    model_client: ModelClient,
) -> dict[str, Any]:
    """Create summaries when the configured trigger is reached."""

    user_message_count = (
        get_message_collection().count_documents(
            {
                "user_id": user_id,
                "session_id": session_id,
                "role": "user",
            }
        )
    )

    result: dict[str, Any] = {
        "triggered": False,
        "session_summary": None,
        "lifetime_summary": None,
        "user_message_count": user_message_count,
    }

    if (
        user_message_count == 0
        or user_message_count
        % SUMMARIZE_EVERY_USER_MSGS
        != 0
    ):
        return result

    result["triggered"] = True

    session_summary = generate_session_summary(
        user_id,
        session_id,
        model_client,
    )

    result["session_summary"] = session_summary

    session_summary_count = (
        get_summary_collection().count_documents(
            {
                "user_id": user_id,
                "scope": "session",
            }
        )
    )

    if session_summary_count % 2 == 0:
        result["lifetime_summary"] = (
            refresh_lifetime_summary(
                user_id,
                model_client,
            )
        )

    return result