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
from contentforge.schemas.request import ArticleRequest
from contentforge.schemas.research import EvidenceItem, ResearchReport, ResearchSource
from contentforge.schemas.review import (
    ReviewDecision,
    ReviewIssue,
    ReviewIssueCategory,
    ReviewReport,
)
from contentforge.schemas.workflow import (
    ArticleWorkflowResult,
    WorkflowReceipt,
    WorkflowStatus,
    WorkflowTraceEvent,
)

__all__ = [
    "ArticleDraft",
    "ArticleOutline",
    "ArticleRequest",
    "ArticleWorkflowResult",
    "DraftSection",
    "EvidenceItem",
    "OutlineSection",
    "PlanningInput",
    "ResearchInput",
    "ResearchReport",
    "ResearchSource",
    "ReviewDecision",
    "ReviewIssue",
    "ReviewIssueCategory",
    "ReviewReport",
    "ReviewingInput",
    "WorkflowReceipt",
    "WorkflowStatus",
    "WorkflowTraceEvent",
    "WritingInput",
]
