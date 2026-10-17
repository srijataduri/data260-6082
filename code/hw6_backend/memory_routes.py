"""FastAPI routes for HW6 MongoDB-backed memory."""

from __future__ import annotations

import json
import time
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pymongo.errors import PyMongoError

from hw6_backend.file_memory import (
    build_file_memory_system_prompt,
)
from hw6_backend.file_memory_commands import (
    handle_memory_command,
)

from hw6_backend.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    SHORT_TERM_N,
)
from hw6_backend.database import (
    ensure_memory_collections,
    get_episode_collection,
    get_message_collection,
    get_summary_collection,
)
from hw6_backend.memory_schemas import (
    AggregateResponse,
    ChatRequest,
    ChatResponse,
    MemoryResponse,
)
from hw6_backend.memory_service import (
    ModelClient,
    SYSTEM_PRIMER,
    build_agent_messages,
    create_session_id,
    extract_episode_candidates,
    format_episodes,
    format_messages,
    get_latest_lifetime_summary,
    get_latest_session_summary,
    load_short_term_messages,
    maybe_update_summaries,
    retrieve_relevant_episodes,
    save_message,
    store_episode_candidates,
)

from hw6_backend.request_metrics import (
    append_request_metric,
    build_request_metric,
)


router = APIRouter(
    tags=["HW6 MongoDB memory"],
)

ensure_memory_collections()

model_client = ModelClient(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0.0,
    num_ctx=4096,
)


def serialize_message(
    document: dict[str, Any],
) -> dict[str, Any]:
    """Convert a MongoDB message to an API object."""

    return {
        "role": document["role"],
        "content": document["content"],
        "created_at": document["created_at"],
    }


def serialize_summary(
    document: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Convert a MongoDB summary to an API object."""

    if document is None:
        return None

    return {
        "session_id": document.get("session_id"),
        "scope": document["scope"],
        "text": document["text"],
        "created_at": document["created_at"],
    }


def serialize_episode(
    document: dict[str, Any],
) -> dict[str, Any]:
    """Convert a MongoDB episode to an API object."""

    result = {
        "session_id": document["session_id"],
        "fact": document["fact"],
        "importance": float(
            document["importance"]
        ),
        "created_at": document["created_at"],
        "similarity": document.get("similarity"),
    }

    return result


@router.post(
    "/api/chat",
    response_model=ChatResponse,
)
def chat(
    request: ChatRequest,
) -> ChatResponse:
    """Reply using short-, long-, and episodic memory."""

    request_started = time.perf_counter()

    session_id = (
        request.session_id
        or create_session_id()
    )

    window_size = (
        request.short_term_n
        if request.short_term_n is not None
        else SHORT_TERM_N
    )

    try:
        if request.message.startswith("/"):
            source_messages = (
                load_short_term_messages(
                    request.user_id,
                    session_id,
                    limit=30,
                )
            )

            source_text = "\n".join(
                message["content"]
                for message in source_messages
                if message.get("role") == "user"
                and not message["content"].startswith("/")
            )

            file_command_result = (
                handle_memory_command(
                    request.message,
                    source_text=source_text,
                )
            )

            reply = json.dumps(
                file_command_result,
                ensure_ascii=False,
                indent=2,
                default=str,
            )

            request_latency_ms = round(
                (
                    time.perf_counter()
                    - request_started
                )
                * 1000,
                2,
            )

            command_metric = build_request_metric(
                user_id=request.user_id,
                session_id=session_id,
                short_term_n=window_size,
                policy=request.memory_policy,
                prompt_tokens=0,
                completion_tokens=0,
                model_latency_ms=0.0,
                request_latency_ms=(
                    request_latency_ms
                ),
                system_primer=(
                    build_file_memory_system_prompt(
                        SYSTEM_PRIMER
                    )
                ),
                long_term_summary=None,
                short_term_window=(
                    source_text or None
                ),
                episodic_facts=None,
                current_message=request.message,
                prompt_overhead=(
                    "File-memory command handled "
                    "without an Ollama call."
                ),
            )

            append_request_metric(
                command_metric
            )

            return ChatResponse(
                user_id=request.user_id,
                session_id=session_id,
                reply=reply,
                memory_used={
                    "short_term_count": 0,
                    "short_term_messages": [],
                    "session_summary": None,
                    "lifetime_summary": None,
                    "episodic_facts": [],
                    "file_memory_command": (
                        file_command_result
                    ),
                },
            )

        user_message_id = save_message(
            request.user_id,
            session_id,
            "user",
            request.message,
        )

        short_term_messages = (
            load_short_term_messages(
                request.user_id,
                session_id,
                limit=window_size,
                exclude_message_id=user_message_id,
            )
        )

        if (
            request.memory_policy
            == "recent_four_eviction"
        ):
            short_term_messages = (
                short_term_messages[-4:]
            )

        session_summary = (
            get_latest_session_summary(
                request.user_id,
                session_id,
            )
        )

        lifetime_summary = (
            get_latest_lifetime_summary(
                request.user_id
            )
        )

        relevant_episodes = (
            retrieve_relevant_episodes(
                request.user_id,
                request.message,
            )
        )

        agent_messages = build_agent_messages(
            request.message,
            short_term_messages,
            session_summary,
            lifetime_summary,
            relevant_episodes,
        )

        model_result = model_client.complete(
            agent_messages,
            temperature=0.0,
        )

        reply = model_result["content"].strip()

        if not reply:
            reply = (
                "I could not generate a response "
                "for this request."
            )

        save_message(
            request.user_id,
            session_id,
            "assistant",
            reply,
        )

        episode_candidates = (
            extract_episode_candidates(
                request.message,
                model_client,
            )
        )

        store_episode_candidates(
            request.user_id,
            session_id,
            episode_candidates,
        )

        maybe_update_summaries(
            request.user_id,
            session_id,
            model_client,
        )

        request_latency_ms = (
            time.perf_counter()
            - request_started
        ) * 1000

        long_term_summary_text = "\n\n".join(
            text
            for text in [
                (
                    lifetime_summary["text"]
                    if lifetime_summary
                    else ""
                ),
                (
                    session_summary["text"]
                    if session_summary
                    else ""
                ),
            ]
            if text
        )

        short_term_window_text = (
            format_messages(short_term_messages)
            if short_term_messages
            else None
        )

        episodic_fact_text = (
            format_episodes(relevant_episodes)
            if relevant_episodes
            else None
        )

        prompt_overhead = (
            "Lifetime summary. Current session summary. "
            "Relevant episodic facts. "
            "Recent session messages."
        )

        request_metric = build_request_metric(
            user_id=request.user_id,
            session_id=session_id,
            short_term_n=window_size,
            policy=request.memory_policy,
            prompt_tokens=model_result[
                "input_tokens"
            ],
            completion_tokens=model_result[
                "output_tokens"
            ],
            model_latency_ms=model_result[
                "latency_ms"
            ],
            request_latency_ms=request_latency_ms,
            system_primer=(
                build_file_memory_system_prompt(
                    SYSTEM_PRIMER
                )
            ),
            long_term_summary=(
                long_term_summary_text or None
            ),
            short_term_window=(
                short_term_window_text
            ),
            episodic_facts=episodic_fact_text,
            current_message=request.message,
            prompt_overhead=prompt_overhead,
        )

        append_request_metric(
            request_metric
        )

        return ChatResponse(
            user_id=request.user_id,
            session_id=session_id,
            reply=reply,
            memory_used={
                "short_term_count": len(
                    short_term_messages
                ),
                "short_term_messages": [
                    serialize_message(message)
                    for message in short_term_messages
                ],
                "session_summary": (
                    session_summary["text"]
                    if session_summary
                    else None
                ),
                "lifetime_summary": (
                    lifetime_summary["text"]
                    if lifetime_summary
                    else None
                ),
                "episodic_facts": [
                    serialize_episode(episode)
                    for episode in relevant_episodes
                ],
            },
        )

    except PyMongoError as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "MongoDB memory service is unavailable: "
                f"{error}"
            ),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "The memory-enabled chat request "
                f"failed: {error}"
            ),
        ) from error


@router.get(
    "/api/memory/{user_id}",
    response_model=MemoryResponse,
)
def get_memory(
    user_id: str,
    message_limit: int = Query(
        default=16,
        ge=1,
        le=50,
    ),
    episode_limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
) -> MemoryResponse:
    """Return recent memory stored for one user."""

    cleaned_user_id = user_id.strip()

    if not cleaned_user_id:
        raise HTTPException(
            status_code=400,
            detail="user_id cannot be blank",
        )

    try:
        recent_messages = list(
            get_message_collection()
            .find(
                {
                    "user_id": cleaned_user_id,
                }
            )
            .sort("created_at", -1)
            .limit(message_limit)
        )

        recent_messages.reverse()

        latest_session_summary = (
            get_summary_collection().find_one(
                {
                    "user_id": cleaned_user_id,
                    "scope": "session",
                },
                sort=[("created_at", -1)],
            )
        )

        latest_lifetime_summary = (
            get_latest_lifetime_summary(
                cleaned_user_id
            )
        )

        recent_episodes = list(
            get_episode_collection()
            .find(
                {
                    "user_id": cleaned_user_id,
                }
            )
            .sort("created_at", -1)
            .limit(episode_limit)
        )

        return MemoryResponse(
            user_id=cleaned_user_id,
            recent_messages=[
                serialize_message(message)
                for message in recent_messages
            ],
            latest_session_summary=(
                serialize_summary(
                    latest_session_summary
                )
            ),
            latest_lifetime_summary=(
                serialize_summary(
                    latest_lifetime_summary
                )
            ),
            recent_episodes=[
                serialize_episode(episode)
                for episode in recent_episodes
            ],
        )

    except PyMongoError as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "MongoDB memory service is unavailable: "
                f"{error}"
            ),
        ) from error


@router.get(
    "/api/aggregate/{user_id}",
    response_model=AggregateResponse,
)
def aggregate_memory(
    user_id: str,
) -> AggregateResponse:
    """Return daily message counts and recent summaries."""

    cleaned_user_id = user_id.strip()

    if not cleaned_user_id:
        raise HTTPException(
            status_code=400,
            detail="user_id cannot be blank",
        )

    try:
        pipeline = [
            {
                "$match": {
                    "user_id": cleaned_user_id,
                }
            },
            {
                "$group": {
                    "_id": {
                        "$dateToString": {
                            "format": "%Y-%m-%d",
                            "date": "$created_at",
                            "timezone": "UTC",
                        }
                    },
                    "count": {
                        "$sum": 1,
                    },
                }
            },
            {
                "$sort": {
                    "_id": 1,
                }
            },
        ]

        daily_counts = list(
            get_message_collection().aggregate(
                pipeline
            )
        )

        recent_summaries = list(
            get_summary_collection()
            .find(
                {
                    "user_id": cleaned_user_id,
                }
            )
            .sort("created_at", -1)
            .limit(6)
        )

        return AggregateResponse(
            user_id=cleaned_user_id,
            daily_message_counts=[
                {
                    "date": item["_id"],
                    "count": item["count"],
                }
                for item in daily_counts
            ],
            recent_summaries=[
                serialize_summary(summary)
                for summary in recent_summaries
            ],
        )

    except PyMongoError as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "MongoDB memory service is unavailable: "
                f"{error}"
            ),
        ) from error