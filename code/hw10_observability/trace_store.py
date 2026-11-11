"""Structured JSON span storage for Homework 10."""

from __future__ import annotations

import fcntl
import json
import time
from dataclasses import (
    asdict,
    dataclass,
    field,
)
from datetime import (
    UTC,
    datetime,
)
from pathlib import Path
from typing import Any

from hw10_observability.config import TRACE_FILE

STAGE_ORDER = (
    "cache_lookup",
    "inbox",
    "planner",
    "tasks",
    "writer",
    "drafts",
    "reviewer",
    "final",
    "evaluation",
)


def utc_now() -> str:
    """Return an ISO-formatted UTC timestamp."""

    return datetime.now(UTC).isoformat()


@dataclass
class TraceSpan:
    """One timed stage in a request trace."""

    trace_id: str
    stage: str
    start_time: str
    end_time: str
    duration_ms: float
    status: str
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class TraceStore:
    """Append and query structured JSON trace spans."""

    def __init__(
        self,
        path: Path = TRACE_FILE,
    ) -> None:
        self.path = path
        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def write(
        self,
        span: TraceSpan,
    ) -> None:
        """Append one complete span safely."""

        if not span.trace_id.strip():
            raise ValueError("trace_id must not be empty")

        if span.stage not in STAGE_ORDER:
            raise ValueError(f"Unsupported trace stage: {span.stage}")

        line = json.dumps(
            asdict(span),
            sort_keys=True,
        )

        with self.path.open(
            "a",
            encoding="utf-8",
        ) as handle:
            fcntl.flock(
                handle.fileno(),
                fcntl.LOCK_EX,
            )
            handle.write(line + "\n")
            handle.flush()
            fcntl.flock(
                handle.fileno(),
                fcntl.LOCK_UN,
            )

    def load_all(
        self,
    ) -> list[dict[str, Any]]:
        """Load every valid span."""

        if not self.path.exists():
            return []

        spans: list[dict[str, Any]] = []

        for line in self.path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()

            if not stripped:
                continue

            try:
                payload = json.loads(stripped)
            except json.JSONDecodeError:
                continue

            if isinstance(payload, dict):
                spans.append(payload)

        return spans

    def get_trace(
        self,
        trace_id: str,
    ) -> list[dict[str, Any]]:
        """Return one trace in required stage order."""

        stage_positions = {
            stage: position for position, stage in enumerate(STAGE_ORDER)
        }

        matching = [
            span for span in self.load_all() if span.get("trace_id") == trace_id
        ]

        return sorted(
            matching,
            key=lambda span: (
                stage_positions.get(
                    str(span.get("stage")),
                    len(STAGE_ORDER),
                ),
                str(
                    span.get(
                        "start_time",
                        "",
                    )
                ),
            ),
        )

    def trace_ids(
        self,
    ) -> list[str]:
        """Return distinct trace IDs."""

        return sorted(
            {str(span["trace_id"]) for span in self.load_all() if span.get("trace_id")}
        )

    def clear(
        self,
    ) -> None:
        """Clear only the HW10 span file."""

        if self.path.exists():
            self.path.unlink()


class SpanTimer:
    """Context manager that records one stage."""

    def __init__(
        self,
        store: TraceStore,
        trace_id: str,
        stage: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.store = store
        self.trace_id = trace_id
        self.stage = stage
        self.metadata = metadata or {}
        self.start_time = ""
        self.started = 0.0

    def __enter__(
        self,
    ) -> SpanTimer:
        self.start_time = utc_now()
        self.started = time.perf_counter()
        return self

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: object,
    ) -> bool:
        del exception_type
        del traceback

        duration_ms = (time.perf_counter() - self.started) * 1000.0

        self.store.write(
            TraceSpan(
                trace_id=self.trace_id,
                stage=self.stage,
                start_time=self.start_time,
                end_time=utc_now(),
                duration_ms=round(
                    duration_ms,
                    3,
                ),
                status=("error" if exception is not None else "ok"),
                error=(str(exception) if exception is not None else None),
                metadata=self.metadata,
            )
        )

        return False
