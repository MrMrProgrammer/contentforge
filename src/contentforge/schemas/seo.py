"""SEO requirements and metadata contracts."""

from pydantic import BaseModel, ConfigDict, Field


class SEORequirements(BaseModel):
    """SEO preferences for an article profile."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    primary_keyword: str = Field(min_length=1)
    secondary_keywords: tuple[str, ...] = ()
    locale: str = Field(default="en", min_length=2, max_length=16)
    max_title_length: int = Field(default=60, ge=20, le=100)
    max_description_length: int = Field(default=160, ge=50, le=320)


class SEOMetadata(BaseModel):
    """Search-facing metadata attached to an article draft."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    meta_title: str = Field(min_length=1, max_length=100)
    meta_description: str = Field(min_length=1, max_length=320)
    slug: str = Field(min_length=1, max_length=200)
    keywords: tuple[str, ...] = ()
