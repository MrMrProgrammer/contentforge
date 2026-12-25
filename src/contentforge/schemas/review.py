"""Structured article review results."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ReviewDecision(StrEnum):
    """Workflow recommendation returned by the Reviewer agent."""

    APPROVED = "approved"
    REVISE = "revise"
    RESEARCH_MORE = "research_more"


class ReviewIssueCategory(StrEnum):
    """Kind of quality issue identified in a draft."""

    UNSUPPORTED_CLAIM = "unsupported_claim"
    COMPLETENESS = "completeness"
    CLARITY = "clarity"
    WRITING_QUALITY = "writing_quality"
    SEO = "seo"


class ReviewIssue(BaseModel):
    """A specific review finding tied to an article location when possible."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    category: ReviewIssueCategory
    description: str = Field(min_length=1)
    section_heading: str | None = None
    evidence_ids: tuple[str, ...] = ()


class ReviewReport(BaseModel):
    """Quality findings and one bounded workflow recommendation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: ReviewDecision
    summary: str = Field(min_length=1)
    issues: tuple[ReviewIssue, ...] = ()
    unsupported_claims: tuple[str, ...] = ()
    factual_support_score: float = Field(ge=0.0, le=1.0)
    completeness_score: float = Field(ge=0.0, le=1.0)
    clarity_score: float = Field(ge=0.0, le=1.0)
    seo_score: float | None = Field(default=None, ge=0.0, le=1.0)
