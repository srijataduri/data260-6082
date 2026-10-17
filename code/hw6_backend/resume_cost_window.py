"""Resume one HW6 Part 3 window experiment safely."""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

from hw6_backend.database import (
    get_message_collection,
)
from hw6_backend.run_cost_experiment import (
    CONVERSATION_MESSAGES,
    RAW_DIR,
    WINDOW_SIZES,
    load_probes,
    load_session_metrics,
    mean_value,
    request_chat,
    score_probe,
)


def load_stored_messages(
    user_id: str,
    session_id: str,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """Load stored user and assistant messages."""

    documents = list(
        get_message_collection()
        .find(
            {
                "user_id": user_id,
                "session_id": session_id,
            }
        )
        .sort("created_at", 1)
    )

    user_messages = [
        document
        for document in documents
        if document["role"] == "user"
    ]

    assistant_messages = [
        document
        for document in documents
        if document["role"] == "assistant"
    ]

    return user_messages, assistant_messages


def run_resumable_window(
    window_size: int,
) -> dict[str, Any]:
    """Resume and finish one window-size experiment."""

    if window_size not in WINDOW_SIZES:
        raise ValueError(
            f"Window must be one of {WINDOW_SIZES}"
        )

    probes = load_probes()

    user_id = (
        f"s6082-cost-window-{window_size}"
    )
    session_id = (
        f"part3-window-{window_size}"
    )

    user_messages, assistant_messages = (
        load_stored_messages(
            user_id,
            session_id,
        )
    )

    if len(user_messages) != len(
        assistant_messages
    ):
        raise RuntimeError(
            "Stored user and assistant message "
            "counts do not match. Wait for the "
            "active request to finish before resuming."
        )

    completed_requests = len(user_messages)

    if completed_requests > 35:
        raise RuntimeError(
            "The session contains more than the "
            "expected 35 requests."
        )

    completed_conversation_turns = min(
        completed_requests,
        30,
    )

    completed_probes = max(
        completed_requests - 30,
        0,
    )

    print(
        f"Window {window_size} resume status:"
    )
    print(
        "Completed conversation turns:",
        completed_conversation_turns,
    )
    print(
        "Completed probes:",
        completed_probes,
    )

    for index in range(
        completed_conversation_turns,
        30,
    ):
        print(
            f"Window {window_size}, "
            f"turn {index + 1}/30",
            flush=True,
        )

        request_chat(
            {
                "user_id": user_id,
                "session_id": session_id,
                "short_term_n": window_size,
                "message": (
                    CONVERSATION_MESSAGES[index]
                ),
            }
        )

        time.sleep(2)

    user_messages, assistant_messages = (
        load_stored_messages(
            user_id,
            session_id,
        )
    )

    if len(user_messages) != 30:
        raise AssertionError(
            "Expected 30 conversation turns before "
            "running probes"
        )

    probe_results: list[dict[str, Any]] = []

    for index in range(completed_probes):
        assistant_index = 30 + index
        answer = assistant_messages[
            assistant_index
        ]["content"]

        probe = probes[index]

        probe_results.append(
            {
                "window_size": window_size,
                "probe_number": index + 1,
                "probe_id": probe["id"],
                "question": probe["question"],
                "answer": answer,
                "expected_criteria": (
                    probe["expected_criteria"]
                ),
                "score": score_probe(
                    answer,
                    probe,
                ),
            }
        )

    for index in range(
        completed_probes,
        5,
    ):
        probe = probes[index]

        print(
            f"Window {window_size}, "
            f"probe {index + 1}/5",
            flush=True,
        )

        response = request_chat(
            {
                "user_id": user_id,
                "session_id": session_id,
                "short_term_n": window_size,
                "message": probe["question"],
            }
        )

        answer = response["reply"]

        probe_results.append(
            {
                "window_size": window_size,
                "probe_number": index + 1,
                "probe_id": probe["id"],
                "question": probe["question"],
                "answer": answer,
                "expected_criteria": (
                    probe["expected_criteria"]
                ),
                "score": score_probe(
                    answer,
                    probe,
                ),
            }
        )

        print(
            "Probe score:",
            probe_results[-1]["score"],
            flush=True,
        )

        time.sleep(2)

    metrics = load_session_metrics(
        session_id
    )

    if len(metrics) < 35:
        raise AssertionError(
            "Expected at least 35 metrics, but found "
            f"{len(metrics)}"
        )

    current_metrics = metrics[-35:]
    conversation_metrics = current_metrics[:30]
    probe_metrics = current_metrics[30:]

    result = {
        "window_size": window_size,
        "user_id": user_id,
        "session_id": session_id,
        "conversation_turns": 30,
        "probe_count": 5,
        "request_metric_count": 35,
        "mean_prompt_tokens_per_turn": (
            mean_value(
                conversation_metrics,
                "prompt_tokens",
            )
        ),
        "mean_completion_tokens_per_turn": (
            mean_value(
                conversation_metrics,
                "completion_tokens",
            )
        ),
        "mean_request_latency_ms": (
            mean_value(
                conversation_metrics,
                "request_latency_ms",
            )
        ),
        "mean_model_latency_ms": (
            mean_value(
                conversation_metrics,
                "model_latency_ms",
            )
        ),
        "mean_probe_prompt_tokens": (
            mean_value(
                probe_metrics,
                "prompt_tokens",
            )
        ),
        "mean_probe_quality_score": round(
            statistics.fmean(
                item["score"]
                for item in probe_results
            ),
            2,
        ),
        "total_prompt_tokens": sum(
            int(item["prompt_tokens"])
            for item in current_metrics
        ),
        "total_completion_tokens": sum(
            int(item["completion_tokens"])
            for item in current_metrics
        ),
    }

    checkpoint = {
        "result": result,
        "probe_results": probe_results,
    }

    checkpoint_path = (
        RAW_DIR
        / f"part3_window_{window_size}_checkpoint.json"
    )

    checkpoint_path.write_text(
        json.dumps(
            checkpoint,
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("WINDOW COMPLETE")
    print(json.dumps(result, indent=2))
    print("Saved:", checkpoint_path)
    print(
        f"PASS: Window {window_size} completed."
    )

    return checkpoint


def main() -> None:
    """Read one window size and resume its experiment."""

    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python resume_cost_window.py "
            "<4|12|30>"
        )

    window_size = int(sys.argv[1])

    run_resumable_window(window_size)


if __name__ == "__main__":
    main()