"""Run the required HW6 Part 2 ten-message conversation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from hw6_backend.database import (
    get_episode_collection,
    get_message_collection,
    get_summary_collection,
)


BASE_URL = "http://localhost:8682"
USER_ID = "s6082-memory-user"
SESSION_ID = "s6082-session-001"

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RAW_DIRECTORY = REPOSITORY_ROOT / "reports" / "hw06" / "raw"

CHAT_RESULTS_PATH = (
    RAW_DIRECTORY / "part2_ten_message_conversation.json"
)

MEMORY_RESULT_PATH = (
    RAW_DIRECTORY / "part2_memory_result.json"
)

AGGREGATE_RESULT_PATH = (
    RAW_DIRECTORY / "part2_aggregate_result.json"
)


MESSAGES = [
    (
        "Remember that I prefer Route 22 for my weekday "
        "commute to downtown San Jose."
    ),
    (
        "My usual boarding stop is Alum Rock Transit Center."
    ),
    (
        "I normally leave for work at 8:15 AM."
    ),
    (
        "Vehicle breakdown alerts are the most important "
        "incident updates for me."
    ),
    (
        "What transit route do I prefer for my commute?"
    ),
    (
        "Remember that I want a warning when Route 22 "
        "has a service delay."
    ),
    (
        "I prefer concise transit updates with the route, "
        "category, and current status."
    ),
    (
        "My backup route is Route 23 when Route 22 "
        "is unavailable."
    ),
    (
        "What is my usual boarding stop?"
    ),
    (
        "Summarize the transit preferences you remember "
        "about me."
    ),
]


def request_json(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Send one JSON request to the local FastAPI server."""

    data = None
    headers = {
        "Accept": "application/json",
    }

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = Request(
        url=f"{BASE_URL}{path}",
        data=data,
        headers=headers,
        method=method,
    )

    with urlopen(
        request,
        timeout=300,
    ) as response:
        return json.loads(
            response.read().decode("utf-8")
        )


def save_json(
    path: Path,
    value: Any,
) -> None:
    """Save formatted JSON evidence."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            value,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def clear_demo_data() -> None:
    """Delete only the controlled Part 2 demonstration data."""

    query = {
        "user_id": USER_ID,
    }

    deleted_messages = (
        get_message_collection()
        .delete_many(query)
        .deleted_count
    )

    deleted_summaries = (
        get_summary_collection()
        .delete_many(query)
        .deleted_count
    )

    deleted_episodes = (
        get_episode_collection()
        .delete_many(query)
        .deleted_count
    )

    print("Cleared messages:", deleted_messages)
    print("Cleared summaries:", deleted_summaries)
    print("Cleared episodes:", deleted_episodes)


def main() -> None:
    """Run and save the controlled memory demonstration."""

    clear_demo_data()

    conversation_results: list[dict[str, Any]] = []

    print()
    print("HW6 Part 2 — Ten-Message Memory Demonstration")
    print("User:", USER_ID)
    print("Session:", SESSION_ID)
    print()

    for number, message in enumerate(
        MESSAGES,
        start=1,
    ):
        print(f"===== Message {number}/10 =====")
        print("User:", message)
        print("Waiting for local Ollama response...")

        response = request_json(
            "POST",
            "/api/chat",
            {
                "user_id": USER_ID,
                "session_id": SESSION_ID,
                "message": message,
            },
        )

        result = {
            "turn": number,
            "request": message,
            "response": response,
        }

        conversation_results.append(result)

        print("Assistant:", response["reply"])
        print(
            "Short-term messages used:",
            response["memory_used"]["short_term_count"],
        )
        print(
            "Session summary used:",
            response["memory_used"]["session_summary"]
            is not None,
        )
        print(
            "Lifetime summary used:",
            response["memory_used"]["lifetime_summary"]
            is not None,
        )
        print(
            "Episodic facts used:",
            len(
                response["memory_used"][
                    "episodic_facts"
                ]
            ),
        )
        print()

    memory_result = request_json(
        "GET",
        f"/api/memory/{USER_ID}",
    )

    aggregate_result = request_json(
        "GET",
        f"/api/aggregate/{USER_ID}",
    )

    save_json(
        CHAT_RESULTS_PATH,
        conversation_results,
    )

    save_json(
        MEMORY_RESULT_PATH,
        memory_result,
    )

    save_json(
        AGGREGATE_RESULT_PATH,
        aggregate_result,
    )

    message_count = (
        get_message_collection().count_documents(
            {
                "user_id": USER_ID,
            }
        )
    )

    summary_count = (
        get_summary_collection().count_documents(
            {
                "user_id": USER_ID,
            }
        )
    )

    episode_count = (
        get_episode_collection().count_documents(
            {
                "user_id": USER_ID,
            }
        )
    )

    print("===== FINAL SUMMARY =====")
    print("User messages sent:", len(MESSAGES))
    print("Stored total messages:", message_count)
    print("Stored summaries:", summary_count)
    print("Stored episodes:", episode_count)
    print(
        "Memory API recent messages:",
        len(memory_result["recent_messages"]),
    )
    print(
        "Aggregate daily rows:",
        len(
            aggregate_result[
                "daily_message_counts"
            ]
        ),
    )

    assert len(conversation_results) == 10
    assert message_count == 20
    assert summary_count >= 2
    assert episode_count >= 1
    assert memory_result["latest_session_summary"]
    assert aggregate_result["daily_message_counts"]

    print(
        "PASS: Ten-message conversation completed."
    )
    print(
        "PASS: Short-, long-, and episodic "
        "memory were stored."
    )
    print(
        "PASS: Memory and aggregate results "
        "were saved."
    )


if __name__ == "__main__":
    main()