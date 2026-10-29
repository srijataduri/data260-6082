"""Reliability helpers for HW8 Kafka experiments."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class IdempotencyStore:
    """Persist successfully processed correlation IDs."""

    def __init__(
        self,
        path: Path,
    ) -> None:
        """Create a store backed by one JSON file."""

        self.path = path
        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not self.path.exists():
            self.path.write_text(
                "[]\n",
                encoding="utf-8",
            )

    def _load(self) -> set[str]:
        """Load processed correlation IDs."""

        values = json.loads(
            self.path.read_text(
                encoding="utf-8",
            )
        )

        return {str(value) for value in values}

    def contains(
        self,
        correlation_id: str,
    ) -> bool:
        """Return whether a message was processed."""

        return correlation_id in self._load()

    def mark_processed(
        self,
        correlation_id: str,
    ) -> None:
        """Persist one successfully processed ID."""

        values = self._load()
        values.add(correlation_id)

        temporary_path = self.path.with_suffix(".tmp")
        temporary_path.write_text(
            json.dumps(
                sorted(values),
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        temporary_path.replace(self.path)


def make_dead_letter(
    payload: dict[str, Any],
    *,
    error: str,
    attempts: int,
    source_topic: str,
) -> dict[str, Any]:
    """Create a structured dead-letter envelope."""

    return {
        "correlation_id": payload.get("correlation_id"),
        "status": "dead_letter",
        "source_topic": source_topic,
        "attempts": attempts,
        "error": error,
        "original_message": payload,
    }


def retry_delay_seconds(
    attempt: int,
) -> float:
    """Return a small exponential retry delay."""

    if attempt < 1:
        raise ValueError("attempt must be at least 1")

    return min(
        0.25 * (2 ** (attempt - 1)),
        2.0,
    )
