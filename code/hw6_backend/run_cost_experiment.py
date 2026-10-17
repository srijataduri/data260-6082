"""Run the HW6 Part 3 short-term memory experiments."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import yaml

from hw6_backend.database import (
    get_episode_collection,
    get_message_collection,
    get_summary_collection,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports" / "hw06"
RAW_DIR = REPORT_DIR / "raw"

API_URL = "http://localhost:8682/api/chat"
METRICS_PATH = RAW_DIR / "chat_request_metrics.jsonl"
PROBES_PATH = REPORT_DIR / "memory_probes.yaml"

WINDOW_SIZES = [4, 12, 30]

CONVERSATION_MESSAGES = [
    (
        "Remember that I prefer Route 22 for my "
        "weekday commute to downtown San Jose."
    ),
    (
        "My usual boarding stop is Alum Rock "
        "Transit Center."
    ),
    "I normally leave for work at 8:15 AM.",
    (
        "Vehicle breakdown alerts are the most "
        "important incident updates for me."
    ),
    (
        "My backup route is Route 23 when Route 22 "
        "is unavailable."
    ),
    (
        "I prefer concise updates that show the "
        "route, category, and current status."
    ),
    "I commute on weekdays rather than weekends.",
    "Downtown San Jose is my usual destination.",
    "Morning transit reliability matters to me.",
    "I want warnings before my normal departure time.",
    "Please keep transit updates short.",
    "Do not invent real-time service information.",
    "I prefer direct answers to route questions.",
    "Construction delays are useful secondary alerts.",
    "Safety incidents should still be mentioned.",
    "I usually plan my commute before breakfast.",
    "I want the route number stated first.",
    "The incident category should appear second.",
    "The current service status should appear third.",
    "I prefer one concise paragraph when possible.",
    "My commute is normally on a weekday morning.",
    "I use public transit to reach downtown.",
    "I want remembered preferences used consistently.",
    "Avoid repeating the same warning unnecessarily.",
    "Tell me when live information is unavailable.",
    "Do not replace my preferred route without asking.",
    "Keep my backup route available in memory.",
    "Remember my boarding location accurately.",
    "Remember my normal departure time accurately.",
    "Retain my most important alert preference.",
]


def request_chat(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Send one chat request and return its JSON response."""

    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(
            request,
            timeout=600,
        ) as response:
            return json.loads(
                response.read().decode("utf-8")
            )
    except HTTPError as error:
        details = error.read().decode(
            "utf-8",
            errors="replace",
        )

        raise RuntimeError(
            f"HTTP {error.code}: {details}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"API connection failed: {error}"
        ) from error


def load_probes() -> list[dict[str, Any]]:
    """Load the five fixed memory probes."""

    with PROBES_PATH.open(
        encoding="utf-8",
    ) as file:
        data = yaml.safe_load(file)

    probes = data["probes"]

    if len(probes) != 5:
        raise ValueError(
            "Exactly five probes are required"
        )

    return probes


def clear_experiment_user(
    user_id: str,
) -> None:
    """Remove earlier data for one experiment user."""

    query = {
        "user_id": user_id,
    }

    get_message_collection().delete_many(query)
    get_summary_collection().delete_many(query)
    get_episode_collection().delete_many(query)


def load_session_metrics(
    session_id: str,
) -> list[dict[str, Any]]:
    """Load logged metrics for one experiment session."""

    if not METRICS_PATH.exists():
        return []

    records: list[dict[str, Any]] = []

    with METRICS_PATH.open(
        encoding="utf-8",
    ) as file:
        for line in file:
            cleaned = line.strip()

            if not cleaned:
                continue

            record = json.loads(cleaned)

            if record.get("session_id") == session_id:
                records.append(record)

    return records


def normalize_text(text: str) -> str:
    """Normalize answer text for deterministic scoring."""

    return " ".join(
        text.lower().split()
    )


def score_probe(
    answer: str,
    probe: dict[str, Any],
) -> int:
    """Score one probe response using the fixed rubric."""

    normalized_answer = normalize_text(answer)

    required_facts = [
        normalize_text(fact)
        for fact in (
            probe["expected_criteria"][
                "required_facts"
            ]
        )
    ]

    if all(
        fact in normalized_answer
        for fact in required_facts
    ):
        return 5

    required_words = {
        word
        for fact in required_facts
        for word in fact.split()
        if len(word) >= 3
    }

    matched_words = {
        word
        for word in required_words
        if word in normalized_answer
    }

    if (
        required_words
        and len(matched_words)
        / len(required_words)
        >= 0.6
    ):
        return 3

    unknown_phrases = [
        "do not know",
        "don't know",
        "no information",
        "not provided",
        "cannot determine",
    ]

    if any(
        phrase in normalized_answer
        for phrase in unknown_phrases
    ):
        return 1

    return 2


def mean_value(
    records: list[dict[str, Any]],
    field: str,
) -> float:
    """Return a rounded mean for one numeric field."""

    return round(
        statistics.fmean(
            float(record[field])
            for record in records
        ),
        2,
    )


def run_window_experiment(
    window_size: int,
    probes: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Run one 30-turn conversation and five probes."""

    user_id = (
        f"s6082-cost-window-{window_size}"
    )
    session_id = (
        f"part3-window-{window_size}"
    )

    clear_experiment_user(user_id)

    print()
    print("=" * 60)
    print(
        f"WINDOW {window_size}: "
        "30 conversation turns"
    )
    print("=" * 60)

    for number, message in enumerate(
        CONVERSATION_MESSAGES,
        start=1,
    ):
        print(
            f"Window {window_size}, "
            f"turn {number}/30"
        )

        request_chat(
            {
                "user_id": user_id,
                "session_id": session_id,
                "short_term_n": window_size,
                "message": message,
            }
        )

    probe_results: list[dict[str, Any]] = []

    print(
        f"Window {window_size}: "
        "running five probes"
    )

    for number, probe in enumerate(
        probes,
        start=1,
    ):
        response = request_chat(
            {
                "user_id": user_id,
                "session_id": session_id,
                "short_term_n": window_size,
                "message": probe["question"],
            }
        )

        answer = response["reply"]
        score = score_probe(
            answer,
            probe,
        )

        probe_result = {
            "window_size": window_size,
            "probe_number": number,
            "probe_id": probe["id"],
            "question": probe["question"],
            "answer": answer,
            "expected_criteria": (
                probe["expected_criteria"]
            ),
            "score": score,
        }

        probe_results.append(probe_result)

        print(
            f"Probe {number}/5: "
            f"score={score}"
        )

    session_metrics = load_session_metrics(
        session_id
    )

    if len(session_metrics) != 35:
        raise AssertionError(
            "Expected 35 request metrics for "
            f"window {window_size}, but found "
            f"{len(session_metrics)}"
        )

    conversation_metrics = session_metrics[:30]
    probe_metrics = session_metrics[30:]

    result = {
        "window_size": window_size,
        "user_id": user_id,
        "session_id": session_id,
        "conversation_turns": 30,
        "probe_count": 5,
        "request_metric_count": len(
            session_metrics
        ),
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
            for item in session_metrics
        ),
        "total_completion_tokens": sum(
            int(item["completion_tokens"])
            for item in session_metrics
        ),
    }

    return result, probe_results


def main() -> None:
    """Run all three short-term-window experiments."""

    RAW_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    probes = load_probes()

    all_results: list[dict[str, Any]] = []
    all_probe_results: list[dict[str, Any]] = []

    started = time.perf_counter()

    print(
        "HW6 Part 3 — Short-Term Window Experiment"
    )
    print(
        "This run performs 105 chat requests and "
        "may take a long time."
    )

    for window_size in WINDOW_SIZES:
        result, probe_results = (
            run_window_experiment(
                window_size,
                probes,
            )
        )

        all_results.append(result)
        all_probe_results.extend(
            probe_results
        )

    elapsed_seconds = round(
        time.perf_counter() - started,
        2,
    )

    output = {
        "student": {
            "name": "Srija Taduri",
            "student_id": "019166082",
            "sid4": "6082",
        },
        "experiment": (
            "HW6 Part 3 short-term window comparison"
        ),
        "conversation_messages": (
            CONVERSATION_MESSAGES
        ),
        "settings": all_results,
        "elapsed_seconds": elapsed_seconds,
    }

    probe_output = {
        "rubric": "1-5",
        "results": all_probe_results,
    }

    short_term_path = (
        RAW_DIR
        / "part3_short_term_results.json"
    )

    probe_path = (
        RAW_DIR
        / "part3_probe_results.json"
    )

    short_term_path.write_text(
        json.dumps(
            output,
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    probe_path.write_text(
        json.dumps(
            probe_output,
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 60)
    print("FINAL WINDOW COMPARISON")
    print("=" * 60)

    for result in all_results:
        print(
            "Window",
            result["window_size"],
            "| mean prompt tokens:",
            result[
                "mean_prompt_tokens_per_turn"
            ],
            "| mean latency ms:",
            result["mean_request_latency_ms"],
            "| mean probe score:",
            result["mean_probe_quality_score"],
        )

    print()
    print(
        "Elapsed seconds:",
        elapsed_seconds,
    )
    print(
        "Saved:",
        short_term_path,
    )
    print(
        "Saved:",
        probe_path,
    )
    print(
        "PASS: All three window sizes completed."
    )
    print(
        "PASS: The same 30-turn conversation was used."
    )
    print(
        "PASS: All five probes were scored per setting."
    )


if __name__ == "__main__":
    main()