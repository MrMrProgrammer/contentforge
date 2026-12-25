"""Structured article outlines and drafts."""

from pydantic import BaseModel, ConfigDict, Field

from contentforge.schemas.seo import SEOMetadata


class OutlineSection(BaseModel):
    """One planned article section and its evidence needs."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    heading: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    key_points: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()


class ArticleOutline(BaseModel):
    """Audience-aware article plan in the requested language."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    objective: str = Field(min_length=1)
    language: str = Field(min_length=2, max_length=16)
    sections: tuple[OutlineSection, ...] = Field(min_length=1)


class DraftSection(BaseModel):
    """Written section with the evidence identifiers used to support it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    heading: str = Field(min_length=1)
    content: str = Field(min_length=1)
    evidence_ids: tuple[str, ...] = ()


class ArticleDraft(BaseModel):
    """Structured article draft produced from an outline and research report."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str = Field(min_length=1)
    language: str = Field(min_length=2, max_length=16)
    introduction: str = Field(min_length=1)
    sections: tuple[DraftSection, ...] = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    seo_metadata: SEOMetadata | None = None
