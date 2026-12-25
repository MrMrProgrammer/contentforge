"""Public request schema for the article workflow."""

from pydantic import BaseModel, ConfigDict, Field


class ArticleRequest(BaseModel):
    """Describe an article request without prescribing generation behavior."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    topic: str = Field(min_length=1)
    audience: str | None = None
    language: str = Field(default="en", min_length=2, max_length=16)
    profile: str | None = None
