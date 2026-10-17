"""Commands for HW6 Part 4 file-based memory."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from hw6_backend.file_memory import (
    MEMORY_PATH,
    consolidate_memory,
    consolidation_status,
    load_memory,
    memory_line_count,
)


COMMAND_DESCRIPTIONS = {
    "/memory": "Show durable facts and consolidation status.",
    "/compact": "Deduplicate and consolidate MEMORY.md.",
    "/dream": "Extract durable facts from conversation text.",
    "/help": "List the available memory commands.",
}


def command_result(
    command: str,
    message: str,
    *,
    data: dict[str, Any] | None = None,
    success: bool = True,
) -> dict[str, Any]:
    """Create a consistent memory-command result."""

    return {
        "command": command,
        "success": success,
        "message": message,
        "data": data or {},
    }


def help_command() -> dict[str, Any]:
    """Return the available file-memory commands."""

    return command_result(
        "/help",
        "Available memory commands.",
        data={
            "commands": COMMAND_DESCRIPTIONS,
        },
    )


def memory_command(
    path: Path = MEMORY_PATH,
) -> dict[str, Any]:
    """Return the current durable memory."""

    memory = load_memory(path)
    status = consolidation_status(path)

    return command_result(
        "/memory",
        "Durable memory loaded.",
        data={
            "content": memory,
            "relevant_line_count": (
                memory_line_count(path)
            ),
            "consolidation_status": status,
        },
    )


def compact_command(
    path: Path = MEMORY_PATH,
) -> dict[str, Any]:
    """Consolidate durable memory immediately."""

    result = consolidate_memory(path)

    return command_result(
        "/compact",
        "Durable memory consolidated.",
        data=result,
    )


def normalize_durable_fact(text: str) -> str:
    """Convert one extracted statement to a fact."""

    cleaned = " ".join(
        text.strip().split()
    ).strip(" .")

    if not cleaned:
        return ""

    replacements = [
        (
            r"^I prefer\b",
            "The user prefers",
        ),
        (
            r"^I normally\b",
            "The user normally",
        ),
        (
            r"^I want\b",
            "The user wants",
        ),
        (
            r"^I use\b",
            "The user uses",
        ),
        (
            r"^I need\b",
            "The user needs",
        ),
        (
            r"^My\b",
            "The user's",
        ),
    ]

    for pattern, replacement in replacements:
        updated = re.sub(
            pattern,
            replacement,
            cleaned,
            flags=re.IGNORECASE,
        )

        if updated != cleaned:
            cleaned = updated
            break

    return cleaned[0].upper() + cleaned[1:]


def extract_durable_facts(
    source_text: str,
) -> list[str]:
    """Extract explicit durable statements from text."""

    candidate_text = source_text.strip()

    if not candidate_text:
        return []

    candidate_text = re.sub(
        r"\bremember that\b",
        "",
        candidate_text,
        flags=re.IGNORECASE,
    )

    sentences = re.split(
        r"[\n.!?]+",
        candidate_text,
    )

    durable_starters = (
        "i prefer",
        "i normally",
        "i want",
        "i use",
        "i need",
        "my ",
    )

    facts: list[str] = []

    for sentence in sentences:
        cleaned = " ".join(
            sentence.strip().split()
        )

        if not cleaned:
            continue

        if not cleaned.casefold().startswith(
            durable_starters
        ):
            continue

        fact = normalize_durable_fact(cleaned)

        if fact and fact not in facts:
            facts.append(fact)

    return facts


def append_durable_facts(
    facts: list[str],
    path: Path = MEMORY_PATH,
) -> dict[str, Any]:
    """Append new non-duplicate facts to MEMORY.md."""

    content = load_memory(path)
    existing_facts = {
        line.strip()[2:].strip().casefold()
        for line in content.splitlines()
        if line.strip().startswith("- ")
    }

    added_facts: list[str] = []

    for fact in facts:
        cleaned_fact = normalize_durable_fact(
            fact
        )

        if not cleaned_fact:
            continue

        normalized = cleaned_fact.casefold()

        if normalized in existing_facts:
            continue

        existing_facts.add(normalized)
        added_facts.append(cleaned_fact)

    if added_facts:
        if "## Dreamed Facts" not in content:
            content = (
                content.rstrip()
                + "\n\n## Dreamed Facts\n"
            )
        else:
            content = content.rstrip() + "\n"

        content += "\n".join(
            f"- {fact}"
            for fact in added_facts
        )

        path.write_text(
            content.rstrip() + "\n",
            encoding="utf-8",
        )

    return {
        "candidate_count": len(facts),
        "added_count": len(added_facts),
        "added_facts": added_facts,
        "relevant_line_count": (
            memory_line_count(path)
        ),
    }


def dream_command(
    source_text: str,
    path: Path = MEMORY_PATH,
) -> dict[str, Any]:
    """Extract and store durable conversation facts."""

    facts = extract_durable_facts(
        source_text
    )

    result = append_durable_facts(
        facts,
        path,
    )

    if not source_text.strip():
        return command_result(
            "/dream",
            (
                "No conversation text was provided "
                "for durable-fact extraction."
            ),
            data=result,
            success=False,
        )

    return command_result(
        "/dream",
        "Durable-fact extraction completed.",
        data=result,
    )


def handle_memory_command(
    command_text: str,
    *,
    source_text: str = "",
    path: Path = MEMORY_PATH,
) -> dict[str, Any]:
    """Dispatch one supported file-memory command."""

    command = (
        command_text.strip()
        .split(maxsplit=1)[0]
        .casefold()
    )

    if command == "/help":
        return help_command()

    if command == "/memory":
        return memory_command(path)

    if command == "/compact":
        return compact_command(path)

    if command == "/dream":
        inline_text = command_text.strip()[
            len("/dream"):
        ].strip()

        dream_source = (
            inline_text
            or source_text
        )

        return dream_command(
            dream_source,
            path,
        )

    return command_result(
        command,
        "Unknown memory command. Use /help.",
        data={
            "available_commands": list(
                COMMAND_DESCRIPTIONS
            ),
        },
        success=False,
    )