"""Deterministic evidence, outline coverage, and SEO quality findings."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class QualityStatus(StrEnum):
    """Result of one deterministic quality check group."""

    PASSED = "passed"
    NEEDS_ATTENTION = "needs_attention"
    NOT_REQUESTED = "not_requested"


class QualityFindingCategory(StrEnum):
    """Machine-checkable content issue category."""

    UNSUPPORTED_CLAIM = "unsupported_claim"
    UNKNOWN_EVIDENCE_REFERENCE = "unknown_evidence_reference"
    SECTION_WITHOUT_EVIDENCE = "section_without_evidence"
    OUTLINE_SECTION_MISSING = "outline_section_missing"
    PROFILE_REQUIRED_TOPIC_MISSING = "profile_required_topic_missing"
    PROFILE_EXCLUDED_TOPIC_PRESENT = "profile_excluded_topic_present"
    PROFILE_TARGET_LENGTH_MISSED = "profile_target_length_missed"
    SEO_METADATA_MISSING = "seo_metadata_missing"
    SEO_TITLE_TOO_LONG = "seo_title_too_long"
    SEO_DESCRIPTION_TOO_LONG = "seo_description_too_long"
    SEO_PRIMARY_KEYWORD_MISSING = "seo_primary_keyword_missing"
    SEO_SECONDARY_KEYWORD_MISSING = "seo_secondary_keyword_missing"


class QualityFinding(BaseModel):
    """A deterministic issue with an optional article location."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    category: QualityFindingCategory
    description: str = Field(min_length=1)
    location: str | None = None


class SEOQualityReport(BaseModel):
    """SEO checks requested by the selected article profile."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: QualityStatus
    findings: tuple[QualityFinding, ...] = ()


class ArticleQualityReport(BaseModel):
    """Deterministic checks alongside the LLM review report."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_status: QualityStatus
    outline_status: QualityStatus
    seo: SEOQualityReport
    evidence_coverage: float = Field(ge=0.0, le=1.0)
    outline_coverage: float = Field(ge=0.0, le=1.0)
    reviewer_unsupported_claims: tuple[str, ...] = ()
    findings: tuple[QualityFinding, ...] = ()
