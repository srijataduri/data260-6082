"""Request-level token and latency metrics for HW6 Part 3."""

from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_METRICS_PATH = (
    PROJECT_ROOT
    / "reports"
    / "hw06"
    / "raw"
    / "chat_request_metrics.jsonl"
)

_METRICS_LOCK = threading.Lock()

_TOKEN_PATTERN = re.compile(
    r"\w+|[^\w\s]",
    flags=re.UNICODE,
)


def utc_now_text() -> str:
    """Return the current UTC timestamp in ISO 8601 format."""

    return datetime.now(
        timezone.utc
    ).isoformat()


def estimate_text_tokens(text: str | None) -> int:
    """
    Return a deterministic token-weight estimate for text.

    Exact total prompt tokens come from Ollama. This estimate is
    used only to divide that exact total among prompt components.
    """

    if not text:
        return 0

    return len(_TOKEN_PATTERN.findall(text))


def allocate_prompt_tokens(
    prompt_tokens: int,
    components: dict[str, str | None],
) -> dict[str, int]:
    """
    Allocate exact Ollama prompt tokens across prompt components.

    Allocation is proportional to deterministic token weights. The
    returned component counts always sum to prompt_tokens.
    """

    if prompt_tokens < 0:
        raise ValueError(
            "prompt_tokens cannot be negative"
        )

    names = list(components)

    if not names:
        return {}

    weights = {
        name: estimate_text_tokens(text)
        for name, text in components.items()
    }

    total_weight = sum(weights.values())

    if prompt_tokens == 0:
        return {
            name: 0
            for name in names
        }

    if total_weight == 0:
        result = {
            name: 0
            for name in names
        }
        result[names[-1]] = prompt_tokens
        return result

    exact_values = {
        name: (
            prompt_tokens
            * weights[name]
            / total_weight
        )
        for name in names
    }

    result = {
        name: int(exact_values[name])
        for name in names
    }

    remaining = (
        prompt_tokens
        - sum(result.values())
    )

    ranked_names = sorted(
        names,
        key=lambda name: (
            exact_values[name]
            - result[name]
        ),
        reverse=True,
    )

    for name in ranked_names[:remaining]:
        result[name] += 1

    return result


def build_request_metric(
    *,
    user_id: str,
    session_id: str,
    short_term_n: int,
    policy: str,
    prompt_tokens: int,
    completion_tokens: int,
    model_latency_ms: float,
    request_latency_ms: float,
    system_primer: str,
    long_term_summary: str | None,
    short_term_window: str | None,
    episodic_facts: str | None,
    current_message: str,
    prompt_overhead: str,
) -> dict[str, Any]:
    """Build one serializable request-metrics record."""

    allocations = allocate_prompt_tokens(
        prompt_tokens,
        {
            "system_primer_tokens": system_primer,
            "long_term_summary_tokens": (
                long_term_summary
            ),
            "short_term_window_tokens": (
                short_term_window
            ),
            "episodic_fact_tokens": (
                episodic_facts
            ),
            "current_message_tokens": (
                current_message
            ),
            "prompt_overhead_tokens": (
                prompt_overhead
            ),
        },
    )

    return {
        "recorded_at": utc_now_text(),
        "user_id": user_id,
        "session_id": session_id,
        "short_term_n": short_term_n,
        "policy": policy,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": (
            prompt_tokens
            + completion_tokens
        ),
        **allocations,
        "model_latency_ms": round(
            model_latency_ms,
            2,
        ),
        "request_latency_ms": round(
            request_latency_ms,
            2,
        ),
        "component_token_method": (
            "Proportional allocation of exact Ollama "
            "prompt_eval_count using deterministic "
            "text-token weights."
        ),
    }


def append_request_metric(
    metric: dict[str, Any],
    path: Path = DEFAULT_METRICS_PATH,
) -> None:
    """Append one metric record as a JSON Lines object."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    line = json.dumps(
        metric,
        ensure_ascii=False,
        sort_keys=True,
    )

    with _METRICS_LOCK:
        with path.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(line)
            file.write("\n")