"""Request and response schemas for HW7 JWT authentication."""

from typing import Literal

from hw4_backend.schemas import UserResponse
from pydantic import BaseModel, Field, field_validator

UserRole = Literal["reader", "writer", "moderator"]


class LoginRequest(BaseModel):
    """Username and password submitted to the login endpoint."""

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        """Normalize usernames before database lookup."""

        cleaned = value.strip().lower()

        if not cleaned:
            raise ValueError("Username cannot be blank")

        return cleaned


class TokenResponse(BaseModel):
    """JWT access token returned after successful authentication."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
