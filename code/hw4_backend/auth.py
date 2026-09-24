"""Database-backed authentication for DATA 260 HW4."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DatabaseSession

from hw4_backend.database import get_db
from hw4_backend.models import User, UserSession
from hw4_backend.schemas import (
    AuthenticationResponse,
    LoginRequest,
    UserResponse,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["HW4 authentication"],
)

COOKIE_NAME = "s6082_hw4_session"
SESSION_DURATION_SECONDS = 3600


def current_utc_time() -> datetime:
    """Return a naive UTC datetime compatible with MySQL DATETIME."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


def verify_password(
    plain_password: str,
    password_hash: str,
) -> bool:
    """Verify a submitted password against its bcrypt hash."""

    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )


def get_current_user(
    session_token: str | None = Cookie(
        default=None,
        alias=COOKIE_NAME,
    ),
    database: DatabaseSession = Depends(get_db),
) -> User:
    """Return the user associated with a valid server-side session."""

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    stored_session = database.scalar(
        select(UserSession).where(
            UserSession.session_token == session_token
        )
    )

    if stored_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session",
        )

    if stored_session.expires_at <= current_utc_time():
        database.delete(stored_session)
        database.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired",
        )

    user = database.get(User, stored_session.user_id)

    if user is None:
        database.delete(stored_session)
        database.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session user was not found",
        )

    return user


@router.post(
    "/login",
    response_model=AuthenticationResponse,
)
def login(
    credentials: LoginRequest,
    response: Response,
    database: DatabaseSession = Depends(get_db),
) -> AuthenticationResponse:
    """Validate credentials and create an opaque server-side session."""

    user = database.scalar(
        select(User).where(
            User.email == credentials.email
        )
    )

    if user is None or not verify_password(
        credentials.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = secrets.token_hex(32)
    created_at = current_utc_time()
    expires_at = created_at + timedelta(
        seconds=SESSION_DURATION_SECONDS
    )

    stored_session = UserSession(
        session_token=token,
        user_id=user.id,
        created_at=created_at,
        expires_at=expires_at,
    )

    database.add(stored_session)
    database.commit()

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_DURATION_SECONDS,
        httponly=True,
        secure=False,
        samesite="lax",
        path="/",
    )

    return AuthenticationResponse(
        authenticated=True,
        user=UserResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=AuthenticationResponse,
)
def authentication_status(
    user: User = Depends(get_current_user),
) -> AuthenticationResponse:
    """Return the currently authenticated user."""

    return AuthenticationResponse(
        authenticated=True,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(
        default=None,
        alias=COOKIE_NAME,
    ),
    database: DatabaseSession = Depends(get_db),
) -> dict[str, bool]:
    """Delete the server-side session and clear its cookie."""

    if session_token:
        stored_session = database.scalar(
            select(UserSession).where(
                UserSession.session_token == session_token
            )
        )

        if stored_session is not None:
            database.delete(stored_session)
            database.commit()

    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
    )

    return {"logged_out": True}