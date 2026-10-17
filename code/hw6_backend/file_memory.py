"""File-based durable memory for DATA 260 HW6 Part 4."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AGENT_PATH = PROJECT_ROOT / "AGENT.md"
MEMORY_PATH = PROJECT_ROOT / "MEMORY.md"

LAST_CONSOLIDATED_PREFIX = "Last-Consolidated:"
MAX_RELEVANT_LINES = 40
MAX_CONSOLIDATION_AGE = timedelta(hours=24)


def utc_now() -> datetime:
    """Return the current timezone-aware UTC time."""

    return datetime.now(timezone.utc)


def load_agent_instructions(
    path: Path = AGENT_PATH,
) -> str:
    """Load durable agent instructions from AGENT.md."""

    if not path.is_file():
        raise FileNotFoundError(
            f"Agent instruction file not found: {path}"
        )

    return path.read_text(encoding="utf-8").strip()


def load_memory(
    path: Path = MEMORY_PATH,
) -> str:
    """Load durable facts from MEMORY.md."""

    if not path.is_file():
        raise FileNotFoundError(
            f"Memory file not found: {path}"
        )

    return path.read_text(encoding="utf-8").strip()


def build_file_memory_system_prompt(
    base_system_prompt: str,
    *,
    agent_path: Path = AGENT_PATH,
    memory_path: Path = MEMORY_PATH,
) -> str:
    """Add AGENT.md and MEMORY.md to a system prompt."""

    sections = [
        base_system_prompt.strip(),
        "## Durable Agent Instructions",
        load_agent_instructions(agent_path),
        "## Durable User Memory",
        load_memory(memory_path),
    ]

    return "\n\n".join(
        section
        for section in sections
        if section
    )


def read_last_consolidation_time(
    path: Path = MEMORY_PATH,
) -> datetime | None:
    """Read the last consolidation timestamp."""

    for line in load_memory(path).splitlines():
        if not line.startswith(
            LAST_CONSOLIDATED_PREFIX
        ):
            continue

        raw_timestamp = line.split(
            ":",
            maxsplit=1,
        )[1].strip()

        try:
            timestamp = datetime.fromisoformat(
                raw_timestamp.replace("Z", "+00:00")
            )
        except ValueError:
            return None

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(
                tzinfo=timezone.utc
            )

        return timestamp.astimezone(timezone.utc)

    return None


def relevant_memory_lines(
    path: Path = MEMORY_PATH,
) -> list[str]:
    """Return non-empty Markdown bullet facts."""

    return [
        line.strip()
        for line in load_memory(path).splitlines()
        if line.strip().startswith("- ")
    ]


def memory_line_count(
    path: Path = MEMORY_PATH,
) -> int:
    """Count relevant durable-memory lines."""

    return len(relevant_memory_lines(path))


def consolidation_status(
    path: Path = MEMORY_PATH,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Describe whether file-memory consolidation is due."""

    current_time = now or utc_now()

    if current_time.tzinfo is None:
        current_time = current_time.replace(
            tzinfo=timezone.utc
        )

    current_time = current_time.astimezone(
        timezone.utc
    )

    last_consolidated = (
        read_last_consolidation_time(path)
    )
    relevant_lines = memory_line_count(path)

    too_many_lines = (
        relevant_lines > MAX_RELEVANT_LINES
    )

    timestamp_missing = last_consolidated is None

    older_than_24_hours = (
        timestamp_missing
        or current_time - last_consolidated
        > MAX_CONSOLIDATION_AGE
    )

    needed = (
        too_many_lines
        or older_than_24_hours
    )

    reasons: list[str] = []

    if too_many_lines:
        reasons.append(
            "MEMORY.md has more than 40 relevant lines"
        )

    if timestamp_missing:
        reasons.append(
            "The last consolidation time is missing "
            "or invalid"
        )
    elif older_than_24_hours:
        reasons.append(
            "More than 24 hours have passed since "
            "the last consolidation"
        )

    return {
        "needed": needed,
        "relevant_line_count": relevant_lines,
        "last_consolidated": (
            last_consolidated.isoformat()
            if last_consolidated
            else None
        ),
        "too_many_lines": too_many_lines,
        "older_than_24_hours": (
            older_than_24_hours
        ),
        "reasons": reasons,
    }


def consolidation_needed(
    path: Path = MEMORY_PATH,
    *,
    now: datetime | None = None,
) -> bool:
    """Return whether either consolidation rule applies."""

    return bool(
        consolidation_status(
            path,
            now=now,
        )["needed"]
    )


def replace_last_consolidation_time(
    content: str,
    timestamp: datetime,
) -> str:
    """Insert or replace the memory timestamp."""

    normalized_timestamp = timestamp.astimezone(
        timezone.utc
    ).isoformat()

    replacement = (
        f"{LAST_CONSOLIDATED_PREFIX} "
        f"{normalized_timestamp}"
    )

    lines = content.splitlines()
    replaced = False

    for index, line in enumerate(lines):
        if line.startswith(
            LAST_CONSOLIDATED_PREFIX
        ):
            lines[index] = replacement
            replaced = True
            break

    if not replaced:
        insertion_index = (
            1 if lines else 0
        )
        lines.insert(
            insertion_index,
            replacement,
        )

    return "\n".join(lines).rstrip() + "\n"


def consolidate_memory(
    path: Path = MEMORY_PATH,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Deduplicate facts and update consolidation time."""

    current_time = now or utc_now()

    if current_time.tzinfo is None:
        current_time = current_time.replace(
            tzinfo=timezone.utc
        )

    original = load_memory(path)
    before_count = memory_line_count(path)

    seen_facts: set[str] = set()
    consolidated_lines: list[str] = []

    for line in original.splitlines():
        stripped = line.strip()

        if not stripped.startswith("- "):
            consolidated_lines.append(line)
            continue

        normalized_fact = (
            stripped[2:]
            .strip()
            .casefold()
        )

        if normalized_fact in seen_facts:
            continue

        seen_facts.add(normalized_fact)
        consolidated_lines.append(
            stripped
        )

    consolidated_content = (
        replace_last_consolidation_time(
            "\n".join(consolidated_lines),
            current_time,
        )
    )

    path.write_text(
        consolidated_content,
        encoding="utf-8",
    )

    after_count = memory_line_count(path)

    return {
        "before_count": before_count,
        "after_count": after_count,
        "removed_count": (
            before_count - after_count
        ),
        "consolidated_at": (
            current_time.astimezone(
                timezone.utc
            ).isoformat()
        ),
    }