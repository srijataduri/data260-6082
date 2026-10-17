"""Run the HW6 Part 3 memory-saving policy experiment."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Any

from hw6_backend.resume_cost_window import (
    load_stored_messages,
)
from hw6_backend.run_cost_experiment import (
    CONVERSATION_MESSAGES,
    RAW_DIR,
    load_probes,
    load_session_metrics,
    mean_value,
    request_chat,
    score_probe,
)


WINDOW_SIZE = 12
POLICY = "recent_four_eviction"
USER_ID = "s6082-cost-compressed"
SESSION_ID = "part3-compression-window-12"


def send_message(
    message: str,
) -> dict[str, Any]:
    """Send one request using the eviction policy."""

    return request_chat(
        {
            "user_id": USER_ID,
            "session_id": SESSION_ID,
            "short_term_n": WINDOW_SIZE,
            "memory_policy": POLICY,
            "message": message,
        }
    )


def main() -> None:
    """Resume and complete the compression experiment."""

    probes = load_probes()

    user_messages, assistant_messages = (
        load_stored_messages(
            USER_ID,
            SESSION_ID,
        )
    )

    if len(user_messages) != len(
        assistant_messages
    ):
        raise RuntimeError(
            "Stored request and response counts "
            "do not match."
        )

    completed_requests = len(user_messages)

    if completed_requests > 35:
        raise RuntimeError(
            "Compression session has more than "
            "35 requests."
        )

    completed_turns = min(
        completed_requests,
        30,
    )

    completed_probes = max(
        completed_requests - 30,
        0,
    )

    print(
        "HW6 Part 3 — Memory-Saving Policy"
    )
    print("Policy:", POLICY)
    print("Configured window:", WINDOW_SIZE)
    print(
        "Effective retained messages:",
        4,
    )
    print(
        "Completed conversation turns:",
        completed_turns,
    )
    print(
        "Completed probes:",
        completed_probes,
    )
    print()

    for index in range(
        completed_turns,
        30,
    ):
        print(
            f"Compression turn {index + 1}/30",
            flush=True,
        )

        send_message(
            CONVERSATION_MESSAGES[index]
        )

        time.sleep(2)

    user_messages, assistant_messages = (
        load_stored_messages(
            USER_ID,
            SESSION_ID,
        )
    )

    if len(user_messages) != 30:
        raise AssertionError(
            "Expected 30 conversation turns "
            "before probes"
        )

    probe_results: list[dict[str, Any]] = []

    for index in range(completed_probes):
        probe = probes[index]
        answer = assistant_messages[
            30 + index
        ]["content"]

        probe_results.append(
            {
                "policy": POLICY,
                "window_size": WINDOW_SIZE,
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
            f"Compression probe {index + 1}/5",
            flush=True,
        )

        response = send_message(
            probe["question"]
        )

        answer = response["reply"]
        score = score_probe(
            answer,
            probe,
        )

        probe_results.append(
            {
                "policy": POLICY,
                "window_size": WINDOW_SIZE,
                "probe_number": index + 1,
                "probe_id": probe["id"],
                "question": probe["question"],
                "answer": answer,
                "expected_criteria": (
                    probe["expected_criteria"]
                ),
                "score": score,
            }
        )

        print(
            "Probe score:",
            score,
            flush=True,
        )

        time.sleep(2)

    metrics = load_session_metrics(
        SESSION_ID
    )

    if len(metrics) < 35:
        raise AssertionError(
            "Expected at least 35 compression "
            f"metrics, but found {len(metrics)}"
        )

    current_metrics = metrics[-35:]
    conversation_metrics = current_metrics[:30]
    probe_metrics = current_metrics[30:]

    if not all(
        metric["policy"] == POLICY
        for metric in current_metrics
    ):
        raise AssertionError(
            "A compression metric has an "
            "incorrect policy label"
        )

    compressed_result = {
        "policy": POLICY,
        "configured_window_size": WINDOW_SIZE,
        "effective_retained_messages": 4,
        "conversation_turns": 30,
        "probe_count": 5,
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
            int(metric["prompt_tokens"])
            for metric in current_metrics
        ),
        "total_completion_tokens": sum(
            int(metric["completion_tokens"])
            for metric in current_metrics
        ),
    }

    baseline_path = (
        RAW_DIR
        / "part3_short_term_results.json"
    )

    with baseline_path.open(
        encoding="utf-8",
    ) as file:
        baseline_data = json.load(file)

    baseline = next(
        setting
        for setting in baseline_data["settings"]
        if setting["window_size"] == 12
    )

    baseline_prompt = float(
        baseline["mean_prompt_tokens_per_turn"]
    )

    compressed_prompt = float(
        compressed_result[
            "mean_prompt_tokens_per_turn"
        ]
    )

    token_savings = (
        baseline_prompt - compressed_prompt
    )

    token_savings_percent = (
        token_savings
        / baseline_prompt
        * 100
    )

    latency_change = (
        compressed_result[
            "mean_request_latency_ms"
        ]
        - baseline["mean_request_latency_ms"]
    )

    probe_quality_change = (
        compressed_result[
            "mean_probe_quality_score"
        ]
        - baseline["mean_probe_quality_score"]
    )

    output = {
        "student": {
            "name": "Srija Taduri",
            "student_id": "019166082",
            "sid4": "6082",
        },
        "policy_description": (
            "Retrieve the configured 12-message "
            "window, then evict older short-term "
            "messages and retain only the newest four. "
            "Session summaries, lifetime summaries, "
            "and episodic facts remain available."
        ),
        "baseline": baseline,
        "compressed": compressed_result,
        "comparison": {
            "mean_prompt_token_savings": round(
                token_savings,
                2,
            ),
            "prompt_token_savings_percent": round(
                token_savings_percent,
                2,
            ),
            "mean_latency_change_ms": round(
                latency_change,
                2,
            ),
            "probe_quality_change": round(
                probe_quality_change,
                2,
            ),
        },
        "probe_results": probe_results,
    }

    output_path = (
        RAW_DIR
        / "part3_compression_results.json"
    )

    output_path.write_text(
        json.dumps(
            output,
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("COMPRESSION COMPARISON")
    print(
        "Baseline mean prompt tokens:",
        baseline_prompt,
    )
    print(
        "Compressed mean prompt tokens:",
        compressed_prompt,
    )
    print(
        "Token savings percent:",
        round(token_savings_percent, 2),
    )
    print(
        "Latency change ms:",
        round(latency_change, 2),
    )
    print(
        "Probe-quality change:",
        round(probe_quality_change, 2),
    )
    print("Saved:", output_path)
    print(
        "PASS: Memory-saving policy experiment completed."
    )


if __name__ == "__main__":
    main()