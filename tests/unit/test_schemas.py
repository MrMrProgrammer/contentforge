"""Validation tests for article generation contracts."""

import pytest
from pydantic import ValidationError

from contentforge.schemas import (
    EvidenceItem,
    ResearchReport,
    ResearchSource,
    ReviewDecision,
)


def test_research_report_requires_evidence_to_reference_known_sources() -> None:
    source = ResearchSource(
        id="source-1",
        title="A source",
        url="https://example.test/research",
    )

    with pytest.raises(ValidationError, match="unknown sources"):
        ResearchReport(
            topic="Topic",
            language="en",
            sources=(source,),
            findings=(
                EvidenceItem(
                    id="finding-1",
                    statement="A finding",
                    source_ids=("missing-source",),
                    evidence="A source detail",
                    confidence=0.8,
                ),
            ),
        )


def test_review_decisions_use_the_documented_values() -> None:
    assert {decision.value for decision in ReviewDecision} == {
        "approved",
        "revise",
        "research_more",
    }
