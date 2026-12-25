"""Workflow-level schemas that do not imply an article was generated."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from contentforge.schemas.request import ArticleRequest


class WorkflowReceipt(BaseModel):
    """Confirm that a request passed through the Phase 1 graph skeleton."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["prepared"]
    request: ArticleRequest
