"""Create or update the three HW7 role-based users."""

from __future__ import annotations

from getpass import getpass

import bcrypt
from hw4_backend.database import db_session_basede26
from hw4_backend.models import User
from sqlalchemy import select

ACCOUNTS = [
    {
        "name": "HW7 Reader",
        "username": "reader",
        "email": "reader@s6082.local",
        "role": "reader",
    },
    {
        "name": "HW7 Writer",
        "username": "writer",
        "email": "writer@s6082.local",
        "role": "writer",
    },
    {
        "name": "Srija Taduri",
        "username": "srija",
        "email": "srija.taduri@sjsu.edu",
        "role": "moderator",
    },
]


def request_password(username: str) -> str:
    """Prompt privately until a valid matching password is entered."""

    while True:
        password = getpass(f"Password for {username}: ")
        confirmation = getpass(f"Confirm password for {username}: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            continue

        if password != confirmation:
            print("Passwords do not match. Try again.")
            continue

        return password


def main() -> None:
    """Upsert all required HW7 users."""

    with db_session_basede26() as database:
        for account in ACCOUNTS:
            password = request_password(account["username"])

            password_hash = bcrypt.hashpw(
                password.encode("utf-8"),
                bcrypt.gensalt(),
            ).decode("utf-8")

            user = database.scalar(
                select(User).where(User.username == account["username"])
            )

            if user is None:
                user = User(
                    **account,
                    password_hash=password_hash,
                )
                database.add(user)
                action = "created"
            else:
                user.name = account["name"]
                user.email = account["email"]
                user.role = account["role"]
                user.password_hash = password_hash
                action = "updated"

            database.flush()

            print(f"{account['username']}: {action}, role={account['role']}")

        database.commit()

    print("HW7 users saved successfully.")


if __name__ == "__main__":
    main()
