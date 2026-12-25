"""Validated request, agent, article, research, and review contracts."""

from contentforge.schemas.agent_inputs import (
    PlanningInput,
    ResearchInput,
    ReviewingInput,
    WritingInput,
)
from contentforge.schemas.article import (
    ArticleDraft,
    ArticleOutline,
    DraftSection,
    OutlineSection,
)
from contentforge.schemas.profiles import ArticleProfile
from contentforge.schemas.quality import (
    ArticleQualityReport,
    QualityFinding,
    QualityFindingCategory,
    QualityStatus,
    SEOQualityReport,
)
from contentforge.schemas.request import ArticleRequest
from contentforge.schemas.research import EvidenceItem, ResearchReport, ResearchSource
from contentforge.schemas.review import (
    ReviewDecision,
    ReviewIssue,
    ReviewIssueCategory,
    ReviewReport,
)
from contentforge.schemas.seo import SEOMetadata, SEORequirements
from contentforge.schemas.workflow import (
    ArticleWorkflowResult,
    WorkflowReceipt,
    WorkflowStatus,
    WorkflowTraceEvent,
)

__all__ = [
    "ArticleDraft",
    "ArticleOutline",
    "ArticleProfile",
    "ArticleQualityReport",
    "ArticleRequest",
    "ArticleWorkflowResult",
    "DraftSection",
    "EvidenceItem",
    "OutlineSection",
    "PlanningInput",
    "ResearchInput",
    "ResearchReport",
    "ResearchSource",
    "QualityFinding",
    "QualityFindingCategory",
    "QualityStatus",
    "ReviewDecision",
    "ReviewIssue",
    "ReviewIssueCategory",
    "ReviewReport",
    "ReviewingInput",
    "SEOQualityReport",
    "SEORequirements",
    "SEOMetadata",
    "WorkflowReceipt",
    "WorkflowStatus",
    "WorkflowTraceEvent",
    "WritingInput",
]
