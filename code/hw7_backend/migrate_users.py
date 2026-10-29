"""Idempotently add HW7 username and role fields to MySQL users."""

from __future__ import annotations

from hw4_backend.database import engine
from sqlalchemy import inspect, text


def column_names() -> set[str]:
    """Return the current users-table column names."""

    inspector = inspect(engine)
    return {column["name"] for column in inspector.get_columns("users")}


def unique_constraint_names() -> set[str]:
    """Return named unique constraints on the users table."""

    inspector = inspect(engine)
    return {
        constraint["name"]
        for constraint in inspector.get_unique_constraints("users")
        if constraint.get("name")
    }


def main() -> None:
    """Apply the HW7 users-table migration safely."""

    columns = column_names()

    with engine.begin() as connection:
        if "username" not in columns:
            connection.execute(
                text(
                    """
                    ALTER TABLE users
                    ADD COLUMN username VARCHAR(100) NULL
                    AFTER name
                    """
                )
            )
            print("Added users.username.")
        else:
            print("users.username already exists.")

        if "role" not in columns:
            connection.execute(
                text(
                    """
                    ALTER TABLE users
                    ADD COLUMN role
                    ENUM('reader', 'writer', 'moderator')
                    NOT NULL DEFAULT 'reader'
                    AFTER password_hash
                    """
                )
            )
            print("Added users.role.")
        else:
            print("users.role already exists.")

        connection.execute(
            text(
                """
                UPDATE users
                SET username = CASE
                    WHEN email = 'srija.taduri@sjsu.edu'
                        THEN 'srija'
                    ELSE CONCAT('user_', id)
                END
                WHERE username IS NULL
                   OR TRIM(username) = ''
                """
            )
        )

        connection.execute(
            text(
                """
                ALTER TABLE users
                MODIFY username VARCHAR(100) NOT NULL
                """
            )
        )

    if "uq_users_username" not in unique_constraint_names():
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    ALTER TABLE users
                    ADD CONSTRAINT uq_users_username
                    UNIQUE (username)
                    """
                )
            )
        print("Added unique username constraint.")
    else:
        print("Unique username constraint already exists.")

    print("HW7 users-table migration complete.")


if __name__ == "__main__":
    main()
