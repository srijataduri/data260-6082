"""Interactive Homework 1 client with token accounting and /stats."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from src.model_client import ModelClient, ModelClientError


AGENT_PATH = REPOSITORY_ROOT / "AGENT.md"


def serialized_history_length(
    messages: list[dict[str, str]],
) -> int:
    """Return the character length of serialized conversation history."""

    serialized = json.dumps(
        messages,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return len(serialized)


def print_stats(
    *,
    turn_count: int,
    cumulative_input_tokens: int,
    cumulative_output_tokens: int,
    messages: list[dict[str, str]],
) -> None:
    """Display statistics without changing conversation history."""

    print("\n--- Conversation Statistics ---")
    print(f"Turn count: {turn_count}")
    print(
        "Cumulative input tokens:",
        cumulative_input_tokens,
    )
    print(
        "Cumulative output tokens:",
        cumulative_output_tokens,
    )
    print(
        "Serialized conversation-history length:",
        serialized_history_length(messages),
    )
    print("-------------------------------\n")


def main() -> int:
    """Run the interactive client."""

    parser = argparse.ArgumentParser(
        description="Homework 1 Ollama client."
    )

    parser.add_argument(
        "--model",
        default="qwen3:8b",
    )

    parser.add_argument(
        "--base-url",
        default="http://localhost:11434",
    )

    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
    )

    arguments = parser.parse_args()

    if not AGENT_PATH.exists():
        print(
            f"ERROR: Missing {AGENT_PATH}",
            file=sys.stderr,
        )
        return 1

    system_prompt = AGENT_PATH.read_text(
        encoding="utf-8"
    ).strip()

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": system_prompt,
        }
    ]

    client = ModelClient(
        model=arguments.model,
        base_url=arguments.base_url,
        temperature=arguments.temperature,
    )

    turn_count = 0
    cumulative_input_tokens = 0
    cumulative_output_tokens = 0

    print("DATA 260 Homework 1 Model Client")
    print("Enter code-review requests.")
    print("Commands: /stats and /exit\n")

    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            user_input = "/exit"

        if not user_input:
            continue

        if user_input == "/stats":
            print_stats(
                turn_count=turn_count,
                cumulative_input_tokens=(
                    cumulative_input_tokens
                ),
                cumulative_output_tokens=(
                    cumulative_output_tokens
                ),
                messages=messages,
            )

            continue

        if user_input == "/exit":
            print("\n--- Final Cumulative Statistics ---")
            print(f"Turn count: {turn_count}")
            print(
                "Cumulative input tokens:",
                cumulative_input_tokens,
            )
            print(
                "Cumulative output tokens:",
                cumulative_output_tokens,
            )
            print("Goodbye.")
            return 0

        messages.append(
            {
                "role": "user",
                "content": user_input,
            }
        )

        try:
            response = client.complete(messages)
        except ModelClientError as error:
            # Remove the unanswered user message.
            messages.pop()

            print(f"ERROR: {error}")
            continue

        assistant_content = response["content"]

        messages.append(
            {
                "role": "assistant",
                "content": assistant_content,
            }
        )

        turn_count += 1
        cumulative_input_tokens += response[
            "input_tokens"
        ]
        cumulative_output_tokens += response[
            "output_tokens"
        ]

        print("\nAssistant:")
        print(assistant_content)

        print("\nTurn token usage:")
        print(
            "Input tokens:",
            response["input_tokens"],
        )
        print(
            "Output tokens:",
            response["output_tokens"],
        )
        print(
            "Total tokens:",
            response["total_tokens"],
        )
        print(
            "Latency ms:",
            response["latency_ms"],
        )
        print()


if __name__ == "__main__":
    raise SystemExit(main())