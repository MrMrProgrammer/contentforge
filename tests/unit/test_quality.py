"""Deterministic article quality evaluation tests."""

from contentforge.quality import evaluate_article_quality
from contentforge.schemas import (
    ArticleDraft,
    ArticleOutline,
    ArticleProfile,
    QualityFindingCategory,
    ResearchReport,
    ReviewReport,
    SEORequirements,
)


def test_quality_reports_unknown_evidence_and_profile_seo_issues() -> None:
    draft = ArticleDraft(
        title="Urban gardens",
        language="en",
        introduction="Urban gardens help cities.",
        sections=(
            {
                "heading": "Small habitats",
                "content": "These gardens help pollinators.",
                "evidence_ids": ("missing",),
            },
        ),
        conclusion="Plan gardens carefully.",
    )
    outline = ArticleOutline(
        title="Urban gardens",
        audience="General readers",
        objective="Explain gardens",
        language="en",
        sections=(
            {"heading": "Small habitats", "purpose": "Explain habitats"},
            {"heading": "Maintenance", "purpose": "Explain care"},
        ),
    )
    research = ResearchReport(
        topic="Urban gardens",
        language="en",
        sources=(),
        findings=(),
    )
    profile = ArticleProfile(
        name="seo",
        audience="General readers",
        required_topics=("native plants",),
        seo=SEORequirements(
            primary_keyword="urban gardens", secondary_keywords=("pollinators",)
        ),
    )

    report = evaluate_article_quality(
        draft=draft,
        outline=outline,
        research=research,
        review=ReviewReport(
            decision="approved",
            summary="Looks good.",
            factual_support_score=0.8,
            completeness_score=0.8,
            clarity_score=0.8,
        ),
        profile=profile,
    )

    categories = {finding.category for finding in report.findings}
    assert QualityFindingCategory.UNKNOWN_EVIDENCE_REFERENCE in categories
    assert QualityFindingCategory.OUTLINE_SECTION_MISSING in categories
    assert QualityFindingCategory.PROFILE_REQUIRED_TOPIC_MISSING in categories
    assert QualityFindingCategory.SEO_METADATA_MISSING in categories
    assert report.evidence_status.value == "needs_attention"
    assert report.outline_coverage == 0.5


def test_quality_marks_seo_not_requested_without_profile_requirements() -> None:
    draft = ArticleDraft(
        title="Urban gardens",
        language="en",
        introduction="An overview.",
        sections=(
            {
                "heading": "Small habitats",
                "content": "Evidence.",
                "evidence_ids": ("f1",),
            },
        ),
        conclusion="End.",
    )
    outline = ArticleOutline(
        title="Urban gardens",
        audience="General readers",
        objective="Explain gardens",
        language="en",
        sections=({"heading": "Small habitats", "purpose": "Explain habitats"},),
    )
    research = ResearchReport(
        topic="Urban gardens",
        language="en",
        sources=(
            {
                "id": "s1",
                "title": "Gardens report",
                "url": "https://example.test/gardens",
            },
        ),
        findings=(
            {
                "id": "f1",
                "statement": "Evidence",
                "source_ids": ("s1",),
                "evidence": "Report evidence",
                "confidence": 0.8,
            },
        ),
    )
    report = evaluate_article_quality(
        draft=draft,
        outline=outline,
        research=research,
        review=ReviewReport(
            decision="approved",
            summary="Looks good.",
            factual_support_score=0.8,
            completeness_score=0.8,
            clarity_score=0.8,
        ),
    )

    assert report.seo.status.value == "not_requested"
    assert report.findings == ()
