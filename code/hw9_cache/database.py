"""SQLite incident storage with a Redis-backed view counter."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from redis import Redis

from hw9_cache.config import (
    DATABASE_PATH,
    INCIDENT_VIEW_KEY_PREFIX,
    REDIS_DB,
    REDIS_HOST,
    REDIS_PORT,
    VIEW_SYNC_INTERVAL,
)


class IncidentDatabaseWithCache:
    """Store incidents in SQLite and count accesses in Redis."""

    def __init__(
        self,
        database_path: Path = DATABASE_PATH,
    ) -> None:
        database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.connection = sqlite3.connect(database_path)
        self.connection.row_factory = sqlite3.Row

        self.redis_client = Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            decode_responses=True,
        )

        if not self.redis_client.ping():
            raise ConnectionError("Redis connection failed")

        self._setup_database()

    def _setup_database(self) -> None:
        """Create the persistent incident table."""

        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                entity_id TEXT PRIMARY KEY,
                incident_title TEXT NOT NULL,
                category TEXT NOT NULL,
                route_number TEXT NOT NULL,
                description TEXT NOT NULL,
                affected_vehicle_count INTEGER NOT NULL,
                view_count INTEGER NOT NULL DEFAULT 0,
                data_version INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        self.connection.commit()

    def create_sample_incident(
        self,
    ) -> str:
        """Create the deterministic Part 1 incident."""

        entity_id = "incident-6082-001"

        self.connection.execute(
            """
            INSERT OR IGNORE INTO incidents (
                entity_id,
                incident_title,
                category,
                route_number,
                description,
                affected_vehicle_count,
                view_count,
                data_version
            )
            VALUES (?, ?, ?, ?, ?, ?, 0, 1)
            """,
            (
                entity_id,
                "Route 22 Downtown Service Delay",
                "Service Delay",
                "22",
                ("Road construction caused a major delay near downtown San Jose."),
                2,
            ),
        )
        self.connection.commit()

        return entity_id

    def get_incident(
        self,
        entity_id: str,
    ) -> dict[str, Any] | None:
        """Return one persistent incident."""

        row = self.connection.execute(
            """
            SELECT *
            FROM incidents
            WHERE entity_id = ?
            """,
            (entity_id,),
        ).fetchone()

        if row is None:
            return None

        return dict(row)

    def increment_incident_views(
        self,
        entity_id: str,
    ) -> int:
        """Increment Redis and sync every tenth view."""

        incident = self.get_incident(entity_id)

        if incident is None:
            raise KeyError(f"Incident not found: {entity_id}")

        key = f"{INCIDENT_VIEW_KEY_PREFIX}{entity_id}"

        if not self.redis_client.exists(key):
            self.redis_client.set(
                key,
                int(incident["view_count"]),
                nx=True,
            )

        count = int(self.redis_client.incr(key))

        if count % VIEW_SYNC_INTERVAL == 0:
            self.connection.execute(
                """
                UPDATE incidents
                SET view_count = ?
                WHERE entity_id = ?
                """,
                (
                    count,
                    entity_id,
                ),
            )
            self.connection.commit()

            print(
                f"[CACHE] Synced views to database entity_id={entity_id} count={count}",
                flush=True,
            )

        return count

    def get_database_view_count(
        self,
        entity_id: str,
    ) -> int:
        """Return the persisted SQLite count."""

        incident = self.get_incident(entity_id)

        if incident is None:
            raise KeyError(f"Incident not found: {entity_id}")

        return int(incident["view_count"])

    def get_redis_view_count(
        self,
        entity_id: str,
    ) -> int:
        """Return the current Redis count."""

        key = f"{INCIDENT_VIEW_KEY_PREFIX}{entity_id}"
        value = self.redis_client.get(key)

        if value is None:
            return 0

        return int(value)

    def reset_incident_views(
        self,
        entity_id: str,
    ) -> None:
        """Reset only the deterministic test counter."""

        self.connection.execute(
            """
            UPDATE incidents
            SET view_count = 0
            WHERE entity_id = ?
            """,
            (entity_id,),
        )
        self.connection.commit()

        key = f"{INCIDENT_VIEW_KEY_PREFIX}{entity_id}"
        self.redis_client.delete(key)

    def update_incident_description(
        self,
        entity_id: str,
        description: str,
    ) -> dict[str, Any]:
        """Update an incident and increment its version."""

        if self.get_incident(entity_id) is None:
            raise KeyError(f"Incident not found: {entity_id}")

        self.connection.execute(
            """
            UPDATE incidents
            SET
                description = ?,
                data_version = data_version + 1
            WHERE entity_id = ?
            """,
            (
                description,
                entity_id,
            ),
        )
        self.connection.commit()

        updated = self.get_incident(entity_id)

        if updated is None:
            raise RuntimeError("Updated incident was not found")

        return updated

    def close(self) -> None:
        """Close SQLite and Redis connections."""

        self.connection.close()
        self.redis_client.close()
