"""Workflow-level schemas that do not imply unreviewed content is approved."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from contentforge.schemas.article import ArticleDraft, ArticleOutline
from contentforge.schemas.quality import ArticleQualityReport
from contentforge.schemas.request import ArticleRequest
from contentforge.schemas.research import ResearchReport
from contentforge.schemas.review import ReviewReport


class WorkflowStatus(StrEnum):
    """Terminal state of one bounded article workflow run."""

    APPROVED = "approved"
    BUDGET_EXHAUSTED = "budget_exhausted"


class WorkflowTraceEvent(BaseModel):
    """Secret-free summary of one agent execution attempt."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    node: str = Field(min_length=1)
    attempt: int = Field(ge=1)
    outcome: Literal["completed", "failed"]
    duration_ms: float = Field(ge=0)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    error_type: str | None = None


class WorkflowReceipt(BaseModel):
    """Confirm that a request passed through the Phase 1 graph skeleton."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    request: ArticleRequest


class ArticleWorkflowResult(BaseModel):
    """All artifacts and trace metadata returned by one bounded workflow run."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request: ArticleRequest
    research: ResearchReport
    outline: ArticleOutline
    draft: ArticleDraft
    review: ReviewReport
    status: WorkflowStatus
    trace_id: str = Field(min_length=1)
    trace_events: tuple[WorkflowTraceEvent, ...]
    agent_calls: int = Field(ge=1)
    research_passes: int = Field(ge=1)
    revision_passes: int = Field(ge=0)
    total_input_tokens: int = Field(default=0, ge=0)
    total_output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(ge=0)
    quality: ArticleQualityReport
