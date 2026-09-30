"""Safely migrate the existing HW4 database for HW5 Part 1."""

from __future__ import annotations

from sqlalchemy import inspect, text

from hw4_backend.database import engine


DEFAULT_AGENCY_EMAIL = "operations@vta.org"


def get_columns(table_name: str) -> set[str]:
    """Return the current column names for a database table."""

    return {
        column["name"]
        for column in inspect(engine).get_columns(table_name)
    }


def get_index_names(table_name: str) -> set[str]:
    """Return index and unique-constraint names."""

    database_inspector = inspect(engine)

    names = {
        index["name"]
        for index in database_inspector.get_indexes(table_name)
        if index.get("name")
    }

    names.update(
        constraint["name"]
        for constraint in database_inspector.get_unique_constraints(
            table_name
        )
        if constraint.get("name")
    )

    return names


def foreign_key_exists(
    table_name: str,
    constrained_column: str,
) -> bool:
    """Check whether a foreign key already exists."""

    for foreign_key in inspect(engine).get_foreign_keys(table_name):
        if constrained_column in foreign_key["constrained_columns"]:
            return True

    return False


def main() -> None:
    """Create the related entity and extend existing incidents."""

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS transit_agencies (
                    id INTEGER AUTO_INCREMENT PRIMARY KEY,
                    agency_name VARCHAR(150) NOT NULL,
                    service_area VARCHAR(200) NOT NULL,
                    contact_email VARCHAR(255) NOT NULL,
                    created_at DATETIME NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME NOT NULL
                        DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP,
                    CONSTRAINT uq_transit_agencies_contact_email
                        UNIQUE (contact_email)
                ) ENGINE=InnoDB
                """
            )
        )

        connection.execute(
            text(
                """
                INSERT INTO transit_agencies (
                    agency_name,
                    service_area,
                    contact_email
                )
                SELECT
                    'Santa Clara Valley Transportation Authority',
                    'Santa Clara County',
                    :contact_email
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM transit_agencies
                    WHERE contact_email = :contact_email
                )
                """
            ),
            {"contact_email": DEFAULT_AGENCY_EMAIL},
        )

        default_agency_id = connection.scalar(
            text(
                """
                SELECT id
                FROM transit_agencies
                WHERE contact_email = :contact_email
                """
            ),
            {"contact_email": DEFAULT_AGENCY_EMAIL},
        )

        columns = get_columns("incidents")

        if "incident_code" not in columns:
            connection.execute(
                text(
                    """
                    ALTER TABLE incidents
                    ADD COLUMN incident_code VARCHAR(20) NULL
                    """
                )
            )

        connection.execute(
            text(
                """
                UPDATE incidents
                SET incident_code =
                    CONCAT('INC-', LPAD(id, 6, '0'))
                WHERE incident_code IS NULL
                   OR incident_code = ''
                """
            )
        )

        connection.execute(
            text(
                """
                ALTER TABLE incidents
                MODIFY incident_code VARCHAR(20) NOT NULL
                """
            )
        )

        if "affected_vehicle_count" not in columns:
            connection.execute(
                text(
                    """
                    ALTER TABLE incidents
                    ADD COLUMN affected_vehicle_count
                        INTEGER NOT NULL DEFAULT 1
                    """
                )
            )

        if "agency_id" not in columns:
            connection.execute(
                text(
                    """
                    ALTER TABLE incidents
                    ADD COLUMN agency_id INTEGER NULL
                    """
                )
            )

        connection.execute(
            text(
                """
                UPDATE incidents
                SET agency_id = :agency_id
                WHERE agency_id IS NULL
                """
            ),
            {"agency_id": default_agency_id},
        )

        connection.execute(
            text(
                """
                ALTER TABLE incidents
                MODIFY agency_id INTEGER NOT NULL
                """
            )
        )

        if "updated_at" not in columns:
            connection.execute(
                text(
                    """
                    ALTER TABLE incidents
                    ADD COLUMN updated_at DATETIME NOT NULL
                        DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP
                    """
                )
            )

    if "uq_incidents_incident_code" not in get_index_names(
        "incidents"
    ):
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE UNIQUE INDEX uq_incidents_incident_code
                    ON incidents (incident_code)
                    """
                )
            )

    if "idx_incidents_agency_id" not in get_index_names("incidents"):
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE INDEX idx_incidents_agency_id
                    ON incidents (agency_id)
                    """
                )
            )

    if not foreign_key_exists("incidents", "agency_id"):
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    ALTER TABLE incidents
                    ADD CONSTRAINT fk_incidents_agency_id
                    FOREIGN KEY (agency_id)
                    REFERENCES transit_agencies(id)
                    ON DELETE RESTRICT
                    """
                )
            )

    print("PASS: HW5 Part 1 database migration completed.")
    print("Created or verified table: transit_agencies")
    print("Preserved and updated existing incidents.")


if __name__ == "__main__":
    main()