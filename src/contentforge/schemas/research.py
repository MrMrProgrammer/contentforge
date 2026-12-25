"""Structured research evidence and source schemas."""

from __future__ import annotations

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, model_validator


class ResearchSource(BaseModel):
    """A source inspected during research."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: AnyHttpUrl
    publisher: str | None = None
    published_at: str | None = None
    snippet: str | None = Field(default=None, max_length=6000)


class EvidenceItem(BaseModel):
    """A finding whose provenance points to one or more reported sources."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    statement: str = Field(min_length=1)
    source_ids: tuple[str, ...] = Field(min_length=1)
    evidence: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)


class ResearchReport(BaseModel):
    """Research findings and unanswered questions for one requested topic."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    topic: str = Field(min_length=1)
    language: str = Field(min_length=2, max_length=16)
    sources: tuple[ResearchSource, ...]
    findings: tuple[EvidenceItem, ...]
    unresolved_questions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    @model_validator(mode="after")
    def validate_source_references(self) -> ResearchReport:
        """Require unique source identifiers and resolvable evidence references."""
        source_ids = [source.id for source in self.sources]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("Research source identifiers must be unique.")
        known_source_ids = set(source_ids)
        for finding in self.findings:
            missing = set(finding.source_ids) - known_source_ids
            if missing:
                raise ValueError(
                    f"Evidence item {finding.id!r} references unknown sources: "
                    f"{', '.join(sorted(missing))}."
                )
        return self
