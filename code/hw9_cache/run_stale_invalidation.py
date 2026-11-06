"""Demonstrate a stale cache hit and invalidation."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from hw9_cache.config import (
    PREFIX,
    SID4,
    STUDENT_NAME,
)
from hw9_cache.database import (
    IncidentDatabaseWithCache,
)
from hw9_cache.semantic_cache import (
    SemanticResponseCache,
)

OUTPUT_PATH = Path("reports/hw09/raw/part3/stale_invalidation_result.json")

ENTITY_ID = "incident-6082-001"
RELATION_RECORD_ID = f"{PREFIX}_rel:{ENTITY_ID}"
QUERY = "What is the current status of the Route 22 Downtown incident?"

ORIGINAL_DESCRIPTION = "Road construction caused a major delay near downtown San Jose."
UPDATED_DESCRIPTION = (
    "Road construction has cleared and Route 22 service has returned to normal."
)


def answer_from_record(
    record: dict[str, Any],
) -> str:
    """Create an answer from the current record."""

    return f"{record['incident_title']}: {record['description']}"


def main() -> None:
    """Show stale retrieval and version invalidation."""

    database = IncidentDatabaseWithCache()
    cache = SemanticResponseCache(threshold=0.85)

    try:
        entity_id = database.create_sample_incident()
        current = database.get_incident(entity_id)

        if current is None:
            raise RuntimeError("Sample incident was not found")

        if current["description"] == ORIGINAL_DESCRIPTION:
            next_description = UPDATED_DESCRIPTION
        else:
            next_description = ORIGINAL_DESCRIPTION

        cache.clear()

        old_answer = answer_from_record(current)
        old_version = str(current["data_version"])

        cache.put(
            query=QUERY,
            answer=old_answer,
            data_version=old_version,
            record_id=RELATION_RECORD_ID,
        )

        time.sleep(0.5)

        initial_match, initial_similarity = cache.search(QUERY)

        if initial_match is None:
            raise AssertionError("Initial cached answer was not found")

        updated = database.update_incident_description(
            entity_id,
            next_description,
        )
        new_answer = answer_from_record(updated)
        new_version = str(updated["data_version"])

        stale_match, stale_similarity = cache.search(QUERY)

        if stale_match is None:
            raise AssertionError("Required stale hit did not occur")

        stale_detected = stale_match.data_version != new_version

        deleted = cache.invalidate_record(RELATION_RECORD_ID)

        after_invalidation, _ = cache.search(QUERY)

        cache.put(
            query=QUERY,
            answer=new_answer,
            data_version=new_version,
            record_id=RELATION_RECORD_ID,
        )

        time.sleep(0.5)

        refreshed_match, refreshed_similarity = cache.search(QUERY)

        if refreshed_match is None:
            raise AssertionError("Refreshed answer was not cached")

        evidence = {
            "student": STUDENT_NAME,
            "sid4": SID4,
            "entity_id": ENTITY_ID,
            "relation_record_id": (RELATION_RECORD_ID),
            "query": QUERY,
            "before_update": {
                "data_version": old_version,
                "description": (current["description"]),
                "cached_answer": old_answer,
                "similarity": round(
                    initial_similarity,
                    6,
                ),
            },
            "database_update": {
                "data_version": new_version,
                "description": (updated["description"]),
                "correct_answer": new_answer,
            },
            "stale_hit": {
                "occurred": True,
                "returned_answer": (stale_match.answer),
                "cached_data_version": (stale_match.data_version),
                "current_data_version": (new_version),
                "similarity": round(
                    stale_similarity,
                    6,
                ),
                "stale_detected": (stale_detected),
            },
            "invalidation": {
                "strategy": (
                    "Compare the cached data-version "
                    "with the current database version "
                    "and delete all semantic documents "
                    "for the changed relation record."
                ),
                "documents_deleted": deleted,
                "cache_miss_after_delete": (after_invalidation is None),
            },
            "refreshed_cache": {
                "answer": (refreshed_match.answer),
                "data_version": (refreshed_match.data_version),
                "similarity": round(
                    refreshed_similarity,
                    6,
                ),
                "matches_current_record": (refreshed_match.answer == new_answer),
            },
            "trade_off": (
                "Version checking prevents stale "
                "answers, but it adds a database "
                "version lookup and invalidation work "
                "when records change."
            ),
        }

        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        OUTPUT_PATH.write_text(
            json.dumps(
                evidence,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        assert initial_match.answer == old_answer
        assert stale_match.answer == old_answer
        assert stale_detected
        assert deleted == 1
        assert after_invalidation is None
        assert refreshed_match.answer == new_answer
        assert refreshed_match.data_version == new_version

        print(f"Student: {STUDENT_NAME} | SID4: {SID4}")
        print("HOMEWORK 9 PART 3: STALE ANSWER AND INVALIDATION")
        print("=" * 72)
        print(
            "Relation record:       ",
            RELATION_RECORD_ID,
        )
        print(
            "Cached version:        ",
            old_version,
        )
        print(
            "Updated DB version:    ",
            new_version,
        )
        print(
            "Stale hit occurred:    ",
            True,
        )
        print(
            "Stale similarity:      ",
            f"{stale_similarity:.4f}",
        )
        print(
            "Version mismatch found:",
            stale_detected,
        )
        print(
            "Documents invalidated: ",
            deleted,
        )
        print(
            "Miss after invalidation:",
            after_invalidation is None,
        )
        print(
            "Fresh answer cached:   ",
            (refreshed_match.answer == new_answer),
        )
        print("=" * 72)
        print("OLD CACHED ANSWER")
        print(old_answer)
        print("-" * 72)
        print("CURRENT CORRECT ANSWER")
        print(new_answer)
        print("=" * 72)
        print("PASS: STALE CACHE HIT DEMONSTRATED")
        print("PASS: VERSION MISMATCH DETECTED")
        print("PASS: RECORD CACHE INVALIDATED")
        print("PASS: CURRENT ANSWER RECACHED")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        cache.close()
        database.close()


if __name__ == "__main__":
    main()
