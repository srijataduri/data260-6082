"""JWT authentication and role-based authorization for HW7."""

from __future__ import annotations

import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from hw4_backend.database import get_db
from hw4_backend.models import User
from hw4_backend.schemas import UserResponse
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session as DatabaseSession

from hw7_backend.schemas import LoginRequest, TokenResponse, UserRole

router = APIRouter(
    prefix="/auth",
    tags=["HW7 JWT authentication"],
)

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_jwt_secret() -> str:
    """Return the JWT secret configured outside source control."""

    secret = os.getenv("HW7_JWT_SECRET", "").strip()

    if len(secret) < 32:
        raise RuntimeError("HW7_JWT_SECRET must contain at least 32 characters")

    return secret


def verify_password(
    plain_password: str,
    password_hash: str,
) -> bool:
    """Verify a submitted password against its bcrypt hash."""

    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )


def create_access_token(user: User) -> str:
    """Create a signed JWT containing identity and role claims."""

    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=ACCESS_TOKEN_MINUTES)

    payload = {
        "sub": user.username,
        "user_id": user.id,
        "role": user.role,
        "iat": issued_at,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def authentication_error(detail: str) -> HTTPException:
    """Create a consistent HTTP 401 response."""

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    database: Annotated[
        DatabaseSession,
        Depends(get_db),
    ],
) -> User:
    """Decode a JWT and return its current database user."""

    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
        )
    except InvalidTokenError as error:
        raise authentication_error("Invalid or expired access token") from error

    username = payload.get("sub")
    user_id = payload.get("user_id")
    role = payload.get("role")

    if (
        not isinstance(username, str)
        or not isinstance(user_id, int)
        or role not in {"reader", "writer", "moderator"}
    ):
        raise authentication_error("Invalid access token claims")

    user = database.scalar(
        select(User).where(
            User.id == user_id,
            User.username == username,
        )
    )

    if user is None:
        raise authentication_error("Token user was not found")

    if user.role != role:
        raise authentication_error("User role has changed")

    return user


def require_roles(
    *allowed_roles: UserRole,
) -> Callable[..., User]:
    """Create a dependency that permits only selected roles."""

    def role_dependency(
        user: Annotated[
            User,
            Depends(get_current_user),
        ],
    ) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "This operation requires one of these roles: "
                    + ", ".join(allowed_roles)
                ),
            )

        return user

    return role_dependency


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    credentials: LoginRequest,
    database: Annotated[
        DatabaseSession,
        Depends(get_db),
    ],
) -> TokenResponse:
    """Authenticate a database user and return a signed JWT."""

    user = database.scalar(select(User).where(User.username == credentials.username))

    if user is None or not verify_password(
        credentials.password,
        user.password_hash,
    ):
        raise authentication_error("Invalid username or password")

    token = create_access_token(user)

    return TokenResponse(
        access_token=token,
        expires_in=ACCESS_TOKEN_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
def current_user_information(
    user: Annotated[
        User,
        Depends(get_current_user),
    ],
) -> UserResponse:
    """Return the user represented by the bearer token."""

    return UserResponse.model_validate(user)
