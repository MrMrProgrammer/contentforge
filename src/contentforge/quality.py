"""Deterministic article evidence, outline, and SEO checks."""

from contentforge.schemas import (
    ArticleDraft,
    ArticleOutline,
    ArticleProfile,
    ArticleQualityReport,
    QualityFinding,
    QualityFindingCategory,
    QualityStatus,
    ResearchReport,
    ReviewReport,
    SEOQualityReport,
)


def evaluate_article_quality(
    *,
    draft: ArticleDraft,
    outline: ArticleOutline,
    research: ResearchReport,
    review: ReviewReport,
    profile: ArticleProfile | None = None,
) -> ArticleQualityReport:
    """Check evidence references, section coverage, and requested SEO fields.

    These checks validate provenance links and editorial requirements. They do
    not prove that a source is true, independent, current, or accurately quoted.
    """
    available_evidence = {finding.id for finding in research.findings}
    quality_findings: list[QualityFinding] = []
    evidence_linked_sections = 0

    for section in draft.sections:
        unknown_ids = set(section.evidence_ids) - available_evidence
        if unknown_ids:
            quality_findings.append(
                QualityFinding(
                    category=QualityFindingCategory.UNKNOWN_EVIDENCE_REFERENCE,
                    description=(
                        "Section references unknown evidence IDs: "
                        + ", ".join(sorted(unknown_ids))
                    ),
                    location=section.heading,
                )
            )
        if section.evidence_ids:
            evidence_linked_sections += 1
        elif section.content.strip():
            quality_findings.append(
                QualityFinding(
                    category=QualityFindingCategory.SECTION_WITHOUT_EVIDENCE,
                    description="Written section has no linked research evidence.",
                    location=section.heading,
                )
            )

    outline_headings = {_normalize(section.heading) for section in outline.sections}
    draft_headings = {_normalize(section.heading) for section in draft.sections}
    missing_headings = outline_headings - draft_headings
    for heading in sorted(missing_headings):
        quality_findings.append(
            QualityFinding(
                category=QualityFindingCategory.OUTLINE_SECTION_MISSING,
                description=(
                    f"Planned outline section is absent from the draft: {heading}."
                ),
                location=heading,
            )
        )

    for claim in review.unsupported_claims:
        quality_findings.append(
            QualityFinding(
                category=QualityFindingCategory.UNSUPPORTED_CLAIM,
                description=claim,
            )
        )

    profile_findings = _evaluate_profile(draft, profile)
    quality_findings.extend(profile_findings)

    evidence_status = (
        QualityStatus.NEEDS_ATTENTION
        if any(
            finding.category
            in {
                QualityFindingCategory.UNSUPPORTED_CLAIM,
                QualityFindingCategory.UNKNOWN_EVIDENCE_REFERENCE,
                QualityFindingCategory.SECTION_WITHOUT_EVIDENCE,
            }
            for finding in quality_findings
        )
        else QualityStatus.PASSED
    )
    outline_status = (
        QualityStatus.NEEDS_ATTENTION if missing_headings else QualityStatus.PASSED
    )
    evidence_coverage = (
        evidence_linked_sections / len(draft.sections) if draft.sections else 1.0
    )
    outline_coverage = (
        (len(outline_headings) - len(missing_headings)) / len(outline_headings)
        if outline_headings
        else 1.0
    )

    seo_report = _evaluate_seo(draft, profile)
    quality_findings.extend(seo_report.findings)
    return ArticleQualityReport(
        evidence_status=evidence_status,
        outline_status=outline_status,
        seo=seo_report,
        evidence_coverage=evidence_coverage,
        outline_coverage=outline_coverage,
        reviewer_unsupported_claims=review.unsupported_claims,
        findings=tuple(quality_findings),
    )


def _evaluate_seo(
    draft: ArticleDraft,
    profile: ArticleProfile | None,
) -> SEOQualityReport:
    requirements = profile.seo if profile is not None else None
    if requirements is None:
        return SEOQualityReport(status=QualityStatus.NOT_REQUESTED)

    findings: list[QualityFinding] = []
    metadata = draft.seo_metadata
    if metadata is None:
        findings.append(
            QualityFinding(
                category=QualityFindingCategory.SEO_METADATA_MISSING,
                description="The selected profile requires SEO metadata.",
            )
        )
    else:
        if len(metadata.meta_title) > requirements.max_title_length:
            findings.append(
                QualityFinding(
                    category=QualityFindingCategory.SEO_TITLE_TOO_LONG,
                    description=(
                        f"SEO title has {len(metadata.meta_title)} characters; "
                        f"the profile allows {requirements.max_title_length}."
                    ),
                    location="meta_title",
                )
            )
        if len(metadata.meta_description) > requirements.max_description_length:
            findings.append(
                QualityFinding(
                    category=QualityFindingCategory.SEO_DESCRIPTION_TOO_LONG,
                    description=(
                        f"SEO description has {len(metadata.meta_description)} "
                        f"characters; the profile allows "
                        f"{requirements.max_description_length}."
                    ),
                    location="meta_description",
                )
            )

    primary = requirements.primary_keyword.casefold()
    searchable_text = " ".join(
        [
            draft.title,
            draft.introduction,
            *(section.content for section in draft.sections),
        ]
    ).casefold()
    if primary not in searchable_text:
        findings.append(
            QualityFinding(
                category=QualityFindingCategory.SEO_PRIMARY_KEYWORD_MISSING,
                description="The primary keyword does not appear in article content.",
            )
        )
    if metadata is not None and primary not in metadata.meta_title.casefold():
        findings.append(
            QualityFinding(
                category=QualityFindingCategory.SEO_PRIMARY_KEYWORD_MISSING,
                description="The primary keyword does not appear in the SEO title.",
                location="meta_title",
            )
        )
    if metadata is not None and primary not in metadata.meta_description.casefold():
        findings.append(
            QualityFinding(
                category=QualityFindingCategory.SEO_PRIMARY_KEYWORD_MISSING,
                description=(
                    "The primary keyword does not appear in the SEO description."
                ),
                location="meta_description",
            )
        )

    for keyword in requirements.secondary_keywords:
        if keyword.casefold() not in searchable_text:
            findings.append(
                QualityFinding(
                    category=QualityFindingCategory.SEO_SECONDARY_KEYWORD_MISSING,
                    description=(
                        f"Secondary keyword is absent from article content: {keyword}."
                    ),
                )
            )
    status = QualityStatus.NEEDS_ATTENTION if findings else QualityStatus.PASSED
    return SEOQualityReport(status=status, findings=tuple(findings))


def _evaluate_profile(
    draft: ArticleDraft,
    profile: ArticleProfile | None,
) -> list[QualityFinding]:
    if profile is None:
        return []

    content = " ".join(
        [
            draft.title,
            draft.introduction,
            *(section.content for section in draft.sections),
            draft.conclusion,
        ]
    )
    normalized_content = content.casefold()
    findings: list[QualityFinding] = []
    for topic in profile.required_topics:
        if topic.casefold() not in normalized_content:
            findings.append(
                QualityFinding(
                    category=QualityFindingCategory.PROFILE_REQUIRED_TOPIC_MISSING,
                    description=f"Required profile topic is missing: {topic}.",
                )
            )
    for topic in profile.excluded_topics:
        if topic.casefold() in normalized_content:
            findings.append(
                QualityFinding(
                    category=QualityFindingCategory.PROFILE_EXCLUDED_TOPIC_PRESENT,
                    description=(
                        f"Excluded profile topic appears in the article: {topic}."
                    ),
                )
            )
    if profile.target_word_count is not None:
        word_count = len(content.split())
        if word_count < profile.target_word_count:
            findings.append(
                QualityFinding(
                    category=QualityFindingCategory.PROFILE_TARGET_LENGTH_MISSED,
                    description=(
                        f"Article has {word_count} whitespace-delimited words; "
                        f"profile target is {profile.target_word_count}."
                    ),
                )
            )
    return findings


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())
