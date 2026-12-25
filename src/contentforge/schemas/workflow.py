"""Workflow-level schemas that do not imply unreviewed content is approved."""

from pydantic import BaseModel, ConfigDict

from contentforge.schemas.article import ArticleDraft, ArticleOutline
from contentforge.schemas.request import ArticleRequest
from contentforge.schemas.research import ResearchReport
from contentforge.schemas.review import ReviewReport


class WorkflowReceipt(BaseModel):
    """Confirm that a request passed through the Phase 1 graph skeleton."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    request: ArticleRequest


class ArticleWorkflowResult(BaseModel):
    """All structured artifacts returned after the linear review pass."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request: ArticleRequest
    research: ResearchReport
    outline: ArticleOutline
    draft: ArticleDraft
    review: ReviewReport
