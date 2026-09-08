from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator


Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=30)]


class PlannerOutput(BaseModel):
    """Required structured output produced by the Planner."""

    summary: str
    tags: list[Tag] = Field(min_length=3, max_length=3)

    @field_validator("summary")
    @classmethod
    def summary_must_have_at_most_25_words(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Summary cannot be empty")

        if len(cleaned.split()) > 25:
            raise ValueError("Summary must contain no more than 25 words")

        return cleaned


class ReviewerFeedback(BaseModel):
    """Structured decision produced by the Reviewer."""

    approved: bool
    issues: list[str] = Field(default_factory=list)