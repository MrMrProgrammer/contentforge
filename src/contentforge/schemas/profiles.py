"""Named article profiles for audience and publication requirements."""

from pydantic import BaseModel, ConfigDict, Field

from contentforge.schemas.seo import SEORequirements


class ArticleProfile(BaseModel):
    """Reusable content guidance selected by name for an article request."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    tone: str = Field(default="clear and informative", min_length=1)
    style_guidance: tuple[str, ...] = ()
    required_topics: tuple[str, ...] = ()
    excluded_topics: tuple[str, ...] = ()
    target_word_count: int | None = Field(default=None, ge=100, le=20_000)
    seo: SEORequirements | None = None
