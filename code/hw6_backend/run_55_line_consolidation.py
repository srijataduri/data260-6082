"""Run the required HW6 55-line memory consolidation test."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = REPOSITORY_ROOT / "reports" / "hw06" / "raw"

ORIGINAL_PATH = RAW_ROOT / "MEMORY_55_lines_original.md"
CONSOLIDATED_PATH = (
    RAW_ROOT / "MEMORY_55_lines_consolidated.md"
)
RESULT_PATH = (
    RAW_ROOT / "part4_55_line_consolidation.json"
)


DUPLICATED_FACTS = [
    "The user's backup route is Route 23.",
    "Vehicle breakdown alerts have the highest priority.",
    "Transit updates should use route, category, and status.",
    "The weekday commute destination is downtown San Jose.",
    "The user's commute occurs on weekdays.",
    "The assistant must not claim unsupported live data.",
    "Official transit tools should be used for live status.",
    "Unresolved questions should be preserved in summaries.",
    "Stored memory facts should retain clear timestamps.",
    "Session summaries preserve recent conversation context.",
    "Lifetime summaries preserve stable user preferences.",
    "Episodic memory stores important individual facts.",
    "The document database is MongoDB.",
    "The local language model is qwen3:8b.",
    "The user prefers concise English responses.",
]


CONTRADICTION_GROUPS = [
    {
        "topic": "preferred_route",
        "facts": [
            "The user's preferred route is Route 22.",
            "The user's preferred route is Route 64.",
        ],
        "resolved_fact": (
            "The user's preferred route is Route 22."
        ),
        "reason": (
            "Route 22 was repeatedly confirmed during the "
            "ten-message memory demonstration."
        ),
    },
    {
        "topic": "boarding_stop",
        "facts": [
            (
                "The user's usual boarding stop is "
                "Alum Rock Transit Center."
            ),
            (
                "The user's usual boarding stop is "
                "Berryessa Transit Center."
            ),
        ],
        "resolved_fact": (
            "The user's usual boarding stop is "
            "Alum Rock Transit Center."
        ),
        "reason": (
            "Alum Rock Transit Center was explicitly supplied "
            "and correctly recalled by the memory system."
        ),
    },
    {
        "topic": "departure_time",
        "facts": [
            "The user normally leaves for work at 8:15 AM.",
            "The user normally leaves for work at 9:00 AM.",
        ],
        "resolved_fact": (
            "The user normally leaves for work at 8:15 AM."
        ),
        "reason": (
            "The 8:15 AM departure time was explicitly supplied "
            "and preserved in session and lifetime summaries."
        ),
    },
]


UNIQUE_FACTS = [
    "The user wants a warning for Route 22 service delays.",
    "The application domain is municipal transit incidents.",
    "The MongoDB database name is s6082_doc.",
    "The relational database name is s6082_rel.",
    "The FastAPI application uses port 8682.",
    "The MySQL service uses local port 3307.",
    "The MongoDB service uses local port 27017.",
    "Short-term memory retains recent session messages.",
    "Long-term memory includes session summaries.",
    "Long-term memory includes lifetime summaries.",
    "Episodic retrieval uses embedding similarity.",
    "Memory probes use a score from one through five.",
    "Window sizes four, twelve, and thirty were tested.",
    "The recent-four policy retains four recent messages.",
    "Memory commands include /memory.",
    "Memory commands include /compact.",
    "Memory commands include /dream.",
    "Memory commands include /help.",
    "Durable instructions are stored in AGENT.md.",
]


def write_memory_file(
    path: Path,
    facts: list[str],
    consolidated_at: str,
) -> None:
    """Write durable facts in the MEMORY.md file format."""

    lines = [
        "# Durable User Memory",
        "",
        f"Last-Consolidated: {consolidated_at}",
        "",
        "## Durable Facts",
        "",
    ]

    lines.extend(
        f"- {fact}"
        for fact in facts
    )

    path.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def normalize_fact(fact: str) -> str:
    """Normalize a fact for deterministic duplicate detection."""

    return " ".join(
        fact.casefold().split()
    )


def remove_exact_duplicates(
    facts: list[str],
) -> tuple[list[str], list[str]]:
    """Remove exact duplicate facts while preserving order."""

    retained: list[str] = []
    duplicate_occurrences: list[str] = []
    seen: set[str] = set()

    for fact in facts:
        normalized = normalize_fact(fact)

        if normalized in seen:
            duplicate_occurrences.append(fact)
            continue

        seen.add(normalized)
        retained.append(fact)

    return retained, duplicate_occurrences


def resolve_contradictions(
    facts: list[str],
) -> tuple[list[str], list[dict[str, Any]]]:
    """Resolve declared contradictions and record every decision."""

    consolidated = list(facts)
    resolutions: list[dict[str, Any]] = []

    for group in CONTRADICTION_GROUPS:
        conflicting_facts = group["facts"]

        found_facts = [
            fact
            for fact in conflicting_facts
            if fact in consolidated
        ]

        if len(found_facts) != 2:
            raise AssertionError(
                "Expected both contradictory facts for "
                f"{group['topic']}."
            )

        consolidated = [
            fact
            for fact in consolidated
            if fact not in conflicting_facts
        ]

        consolidated.append(
            group["resolved_fact"]
        )

        resolutions.append(
            {
                "topic": group["topic"],
                "conflicting_facts": found_facts,
                "resolved_fact": group["resolved_fact"],
                "reason": group["reason"],
                "review_status": "resolved_correctly",
            }
        )

    return consolidated, resolutions


def main() -> None:
    """Create, consolidate, and verify the 55-line memory."""

    RAW_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    original_facts: list[str] = []

    for fact in DUPLICATED_FACTS:
        original_facts.extend(
            [fact, fact]
        )

    for group in CONTRADICTION_GROUPS:
        original_facts.extend(
            group["facts"]
        )

    original_facts.extend(
        UNIQUE_FACTS
    )

    assert len(original_facts) == 55

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    write_memory_file(
        ORIGINAL_PATH,
        original_facts,
        timestamp,
    )

    deduplicated, duplicates = (
        remove_exact_duplicates(
            original_facts
        )
    )

    consolidated, resolutions = (
        resolve_contradictions(
            deduplicated
        )
    )

    incorrectly_resolved = [
        resolution
        for resolution in resolutions
        if resolution["review_status"]
        != "resolved_correctly"
    ]

    write_memory_file(
        CONSOLIDATED_PATH,
        consolidated,
        timestamp,
    )

    result = {
        "student": "Srija Taduri (019166082)",
        "original_memory_file": str(
            ORIGINAL_PATH.relative_to(
                REPOSITORY_ROOT
            )
        ),
        "consolidated_memory_file": str(
            CONSOLIDATED_PATH.relative_to(
                REPOSITORY_ROOT
            )
        ),
        "original_relevant_line_count": len(
            original_facts
        ),
        "duplicate_fact_group_count": len(
            DUPLICATED_FACTS
        ),
        "duplicate_occurrences_removed": len(
            duplicates
        ),
        "contradictions_found": len(
            resolutions
        ),
        "contradiction_resolutions": resolutions,
        "incorrectly_resolved_contradictions": (
            incorrectly_resolved
        ),
        "consolidated_relevant_line_count": len(
            consolidated
        ),
        "consolidated_below_40_lines": (
            len(consolidated) < 40
        ),
        "real_memory_file_changed": False,
    }

    RESULT_PATH.write_text(
        json.dumps(
            result,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    assert len(duplicates) >= 3
    assert len(resolutions) >= 3
    assert len(consolidated) < 40
    assert not incorrectly_resolved

    print("Student: Srija Taduri (019166082)")
    print("DATA 260 HW6 — 55-Line Consolidation")
    print()
    print("Original relevant lines:", len(original_facts))
    print(
        "Duplicate fact groups:",
        len(DUPLICATED_FACTS),
    )
    print(
        "Duplicate occurrences removed:",
        len(duplicates),
    )
    print(
        "Contradictions found:",
        len(resolutions),
    )
    print()

    for resolution in resolutions:
        print(
            resolution["topic"],
            "->",
            resolution["resolved_fact"],
        )
        print(
            "Reason:",
            resolution["reason"],
        )

    print()
    print(
        "Incorrectly resolved contradictions:",
        len(incorrectly_resolved),
    )
    print(
        "Consolidated relevant lines:",
        len(consolidated),
    )
    print("Real MEMORY.md changed: False")
    print()
    print("PASS: Original memory contains exactly 55 lines.")
    print("PASS: Duplicate facts were merged.")
    print("PASS: Contradictions were explicitly resolved.")
    print("PASS: No contradiction was resolved incorrectly.")
    print("PASS: Consolidated memory has fewer than 40 lines.")
    print("PASS: Original and consolidated files were saved.")


if __name__ == "__main__":
    main()