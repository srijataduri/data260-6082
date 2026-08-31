"""Planner -> Reviewer -> Finalizer demo for DATA 260 Homework 1."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


# Allow this script to import the root-level src package.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from src.model_client import ModelClient, ModelClientError


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "because",
    "by", "for", "from", "has", "have", "in", "is", "it",
    "near", "of", "on", "or", "that", "the", "this", "to",
    "was", "were", "will", "with",
}


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract and parse the first JSON object in a model response."""

    cleaned = text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )

    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)

        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start:end + 1])

            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    return {}


def tokenize(text: str) -> list[str]:
    """Return lowercase words suitable for fallback tags."""

    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def create_fallback_tags(title: str, content: str) -> list[str]:
    """Create content-grounded fallback tags without hardcoding a domain."""

    words = [
        word
        for word in tokenize(f"{title} {content}")
        if word not in STOP_WORDS and len(word) > 1
    ]

    phrases: list[str] = []

    for size in (2, 1):
        candidates = (
            " ".join(words[index:index + size])
            for index in range(len(words) - size + 1)
        )

        counts = Counter(candidates)

        for phrase, _ in counts.most_common():
            if phrase not in phrases:
                phrases.append(phrase)

            if len(phrases) == 3:
                return phrases

    while len(phrases) < 3:
        phrases.append(f"topic {len(phrases) + 1}")

    return phrases


def normalize_tags(
    value: Any,
    title: str,
    content: str,
) -> list[str]:
    """Return exactly three unique, non-empty tags."""

    normalized: list[str] = []

    if isinstance(value, list):
        for item in value:
            tag = " ".join(str(item).strip().split())

            if tag and tag.lower() not in {
                existing.lower() for existing in normalized
            }:
                normalized.append(tag)

            if len(normalized) == 3:
                break

    for fallback in create_fallback_tags(title, content):
        if fallback.lower() not in {
            existing.lower() for existing in normalized
        }:
            normalized.append(fallback)

        if len(normalized) == 3:
            break

    return normalized[:3]


def normalize_summary(value: Any, content: str) -> str:
    """Return a non-empty summary containing at most 25 words."""

    summary = " ".join(str(value or "").strip().split())

    if not summary:
        summary = " ".join(content.strip().split())

    words = summary.split()

    if len(words) > 25:
        summary = " ".join(words[:25])

    summary = summary.rstrip(" .!?")

    if not summary:
        summary = "No summary available"

    return f"{summary}."


def normalize_agent_output(
    result: dict[str, Any],
    title: str,
    content: str,
) -> dict[str, Any]:
    """Coerce model output into the required agent schema."""

    tags = normalize_tags(
        result.get("tags", []),
        title,
        content,
    )

    summary = normalize_summary(
        result.get("summary", ""),
        content,
    )

    issues = result.get("issues", [])

    if not isinstance(issues, list):
        issues = [str(issues)]

    return {
        "tags": tags,
        "summary": summary,
        "issues": [
            " ".join(str(issue).split())
            for issue in issues
            if str(issue).strip()
        ],
    }


def run_pipeline(
    title: str,
    content: str,
    *,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
    temperature: float = 0.0,
    num_ctx: int = 4096,
) -> dict[str, Any]:
    """Run the two-agent pipeline and deterministic finalization."""

    client = ModelClient(
        model=model,
        base_url=base_url,
        temperature=temperature,
        num_ctx=num_ctx,
    )

    planner_messages = [
        {
            "role": "system",
            "content": (
                "You are Planner. Produce exactly three specific topical "
                "tags and one summary containing no more than 25 words. "
                "Derive everything only from the supplied title and content. "
                "Avoid generic tags. Return only JSON with keys tags, "
                "summary, and issues. tags must be an array of three strings, "
                "summary must be one string, and issues must be an array."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Title: {title}\n"
                f"Content: {content}"
            ),
        },
    ]

    planner_response = client.complete(
        planner_messages,
        temperature=temperature,
        json_format=True,
    )

    planner_parsed = extract_json_object(
        planner_response["content"]
    )

    planner_output = normalize_agent_output(
        planner_parsed,
        title,
        content,
    )

    reviewer_messages = [
        {
            "role": "system",
            "content": (
                "You are Reviewer. Check whether the Planner produced exactly "
                "three specific, content-grounded tags and a one-sentence "
                "summary of no more than 25 words. Correct any problem. "
                "If you change anything, explain it briefly in issues. "
                "If nothing needs changing, preserve the Planner output and "
                "use an empty issues array. Return only JSON with keys tags, "
                "summary, and issues."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Original title: {title}\n"
                f"Original content: {content}\n"
                "Planner output:\n"
                f"{json.dumps(planner_output, ensure_ascii=False)}"
            ),
        },
    ]

    reviewer_response = client.complete(
        reviewer_messages,
        temperature=temperature,
        json_format=True,
    )

    reviewer_parsed = extract_json_object(
        reviewer_response["content"]
    )

    reviewer_output = normalize_agent_output(
        reviewer_parsed,
        title,
        content,
    )

    # Deterministic finalization step, not a third agent.
    final_output = {
        "tags": normalize_tags(
            reviewer_output["tags"],
            title,
            content,
        ),
        "summary": normalize_summary(
            reviewer_output["summary"],
            content,
        ),
    }

    if len(final_output["tags"]) != 3:
        raise ValueError("Final output must contain exactly three tags")

    if len(final_output["summary"].split()) > 25:
        raise ValueError("Final summary exceeds 25 words")

    return {
        "planner": planner_output,
        "reviewer": reviewer_output,
        "final": final_output,
        "usage": {
            "planner": {
                "input_tokens": planner_response["input_tokens"],
                "output_tokens": planner_response["output_tokens"],
                "total_tokens": planner_response["total_tokens"],
                "latency_ms": planner_response["latency_ms"],
            },
            "reviewer": {
                "input_tokens": reviewer_response["input_tokens"],
                "output_tokens": reviewer_response["output_tokens"],
                "total_tokens": reviewer_response["total_tokens"],
                "latency_ms": reviewer_response["latency_ms"],
            },
        },
        "pipeline_latency_ms": round(
            planner_response["latency_ms"]
            + reviewer_response["latency_ms"],
            2,
        ),
        "temperature": temperature,
        "model": model,
    }


def main() -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description="Run the Homework 1 agent pipeline."
    )

    parser.add_argument("--title", required=True)
    parser.add_argument("--content", required=True)
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument(
        "--base-url",
        default="http://localhost:11434",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
    )
    parser.add_argument(
        "--num-ctx",
        type=int,
        default=4096,
    )

    arguments = parser.parse_args()

    try:
        result = run_pipeline(
            title=arguments.title,
            content=arguments.content,
            model=arguments.model,
            base_url=arguments.base_url,
            temperature=arguments.temperature,
            num_ctx=arguments.num_ctx,
        )
    except (ModelClientError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("\n--- Planner Output ---")
    print(json.dumps(result["planner"], indent=2))

    print("\nPlanner token usage:")
    print(json.dumps(result["usage"]["planner"], indent=2))

    print("\n--- Reviewer Output ---")
    print(json.dumps(result["reviewer"], indent=2))

    print("\nReviewer token usage:")
    print(json.dumps(result["usage"]["reviewer"], indent=2))

    print("\n--- Finalized Output ---")
    print(json.dumps(result["final"], indent=2))

    print(
        "\nPipeline latency:",
        result["pipeline_latency_ms"],
        "ms",
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())