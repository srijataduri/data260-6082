"""Create or update the local HW4 demonstration user."""

from __future__ import annotations

from getpass import getpass

import bcrypt
from sqlalchemy import select

from hw4_backend.database import db_session_basede26
from hw4_backend.models import User


def main() -> None:
    """Prompt for user information and store a bcrypt password hash."""

    name = input("Name: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass("Password: ")
    confirmation = getpass("Confirm password: ")

    if not name:
        raise ValueError("Name cannot be blank")

    if "@" not in email:
        raise ValueError("Enter a valid email address")

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")

    if password != confirmation:
        raise ValueError("Passwords do not match")

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    with db_session_basede26() as database:
        user = database.scalar(
            select(User).where(User.email == email)
        )

        if user is None:
            user = User(
                name=name,
                email=email,
                password_hash=password_hash,
            )
            database.add(user)
            action = "created"
        else:
            user.name = name
            user.password_hash = password_hash
            action = "updated"

        database.commit()
        database.refresh(user)

        print(
            f"User {action}: "
            f"id={user.id}, name={user.name}, email={user.email}"
        )


if __name__ == "__main__":
    main()