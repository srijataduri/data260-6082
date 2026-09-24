"""Add the HW4 incident category index."""

from __future__ import annotations

from sqlalchemy import text

from hw4_backend.database import engine


INDEX_NAME = "idx_incidents_category"


def main() -> None:
    """Create the category index if it does not already exist."""

    check_statement = text(
        """
        SELECT COUNT(*)
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = 'incidents'
          AND index_name = :index_name
        """
    )

    with engine.begin() as connection:
        index_exists = connection.execute(
            check_statement,
            {"index_name": INDEX_NAME},
        ).scalar_one()

        if index_exists:
            print(f"Index already exists: {INDEX_NAME}")
            return

        connection.execute(
            text(
                "CREATE INDEX idx_incidents_category "
                "ON incidents (category)"
            )
        )

        print(f"Index created: {INDEX_NAME}")


if __name__ == "__main__":
    main()