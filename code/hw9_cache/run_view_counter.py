"""Demonstrate the HW9 Redis-backed incident view counter."""

from __future__ import annotations

import json
from pathlib import Path

from hw9_cache.config import (
    INCIDENT_VIEW_KEY_PREFIX,
    PREFIX,
    VIEW_SYNC_INTERVAL,
)
from hw9_cache.database import (
    IncidentDatabaseWithCache,
)

OUTPUT_PATH = Path("reports/hw09/raw/part1/view_counter_result.json")


def main() -> None:
    """Run 25 incident accesses and verify persistence."""

    database = IncidentDatabaseWithCache()

    try:
        entity_id = database.create_sample_incident()
        database.reset_incident_views(entity_id)

        redis_key = f"{INCIDENT_VIEW_KEY_PREFIX}{entity_id}"

        access_records: list[dict[str, int]] = []
        synchronization_points: list[int] = []

        print("Student: Srija Taduri | SID4: 6082")
        print("HOMEWORK 9 PART 1: REDIS INCIDENT VIEW COUNTER")
        print("=" * 64)
        print(f"Incident ID: {entity_id}")
        print(f"Redis key:  {redis_key}")
        print()
        print("=== Testing Counter ===")
        print()

        for access_number in range(1, 26):
            total = database.increment_incident_views(entity_id)
            database_count = database.get_database_view_count(entity_id)

            print(f"Access #{access_number}: Total = {total}")

            if total % VIEW_SYNC_INTERVAL == 0:
                synchronization_points.append(total)
                print(f"PASS: Synced views to database at {total}")

            access_records.append(
                {
                    "access_number": (access_number),
                    "redis_count": total,
                    "database_count": (database_count),
                }
            )

        redis_count = database.get_redis_view_count(entity_id)
        database_count = database.get_database_view_count(entity_id)

        evidence = {
            "student": "Srija Taduri",
            "sid4": 6082,
            "prefix": PREFIX,
            "entity_id": entity_id,
            "redis_key": redis_key,
            "accesses": 25,
            "redis_count": redis_count,
            "database_count": database_count,
            "sync_interval": (VIEW_SYNC_INTERVAL),
            "synchronization_points": (synchronization_points),
            "all_keys_prefixed": (redis_key.startswith(f"{PREFIX}:")),
            "records": access_records,
        }

        assert evidence["all_keys_prefixed"]
        assert redis_count == 25
        assert database_count == 20
        assert synchronization_points == [
            10,
            20,
        ]
        assert len(access_records) == 25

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

        print()
        print("=" * 64)
        print("FINAL COUNTER STATE")
        print(f"Redis current count:    {redis_count}")
        print(f"Database persisted count: {database_count}")
        print(f"Synchronization points: {synchronization_points}")
        print("=" * 64)
        print("PASS: 25 ACCESSES RECORDED")
        print("PASS: DATABASE SYNCED AT 10 AND 20")
        print("PASS: ALL REDIS KEYS USE s6082 PREFIX")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        database.close()


if __name__ == "__main__":
    main()
