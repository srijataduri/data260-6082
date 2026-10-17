"""Pydantic request and response schemas for HW6 memory APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


MemoryRole = Literal["user", "assistant"]
SummaryScope = Literal["session", "user"]


class ChatRequest(BaseModel):
    """Request body accepted by POST /api/chat."""

    user_id: str = Field(
        min_length=1,
        max_length=100,
    )

    session_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    short_term_n: int | None = Field(
        default=None,
        ge=1,
        le=50,
        description=(
            "Optional controlled short-term window "
            "used for HW6 Part 3 experiments."
        ),
    )

    memory_policy: Literal[
        "baseline",
        "recent_four_eviction",
    ] = Field(
        default="baseline",
        description=(
            "Memory-saving policy used for "
            "HW6 Part 3 experiments."
        ),
    )

    message: str = Field(
        min_length=1,
        max_length=5000,
    )

    @field_validator(
        "user_id",
        "session_id",
        "message",
        mode="before",
    )
    @classmethod
    def trim_text(
        cls,
        value: object,
    ) -> object:
        """Remove surrounding whitespace from text inputs."""

        if isinstance(value, str):
            return value.strip()

        return value


class StoredMessage(BaseModel):
    """Serializable representation of one stored message."""

    role: MemoryRole
    content: str
    created_at: datetime


class StoredSummary(BaseModel):
    """Serializable representation of one stored summary."""

    session_id: str | None
    scope: SummaryScope
    text: str
    created_at: datetime


class StoredEpisode(BaseModel):
    """Serializable representation of one episodic fact."""

    session_id: str
    fact: str
    importance: float = Field(
        ge=0,
        le=1,
    )
    created_at: datetime
    similarity: float | None = None


class MemoryUsed(BaseModel):
    """Memory components supplied to the model for one turn."""

    short_term_count: int = Field(
        ge=0,
    )
    short_term_messages: list[StoredMessage]
    session_summary: str | None
    lifetime_summary: str | None
    episodic_facts: list[StoredEpisode]
    file_memory_command: dict[str, Any] | None = None


class ChatResponse(BaseModel):
    """Response returned by POST /api/chat."""

    user_id: str
    session_id: str
    reply: str
    memory_used: MemoryUsed


class MemoryResponse(BaseModel):
    """Response returned by GET /api/memory/{user_id}."""

    user_id: str
    recent_messages: list[StoredMessage]
    latest_session_summary: StoredSummary | None
    latest_lifetime_summary: StoredSummary | None
    recent_episodes: list[StoredEpisode]


class DailyMessageCount(BaseModel):
    """Message count for one UTC calendar date."""

    date: str
    count: int = Field(
        ge=0,
    )


class AggregateResponse(BaseModel):
    """Response returned by GET /api/aggregate/{user_id}."""

    user_id: str
    daily_message_counts: list[DailyMessageCount]
    recent_summaries: list[StoredSummary]