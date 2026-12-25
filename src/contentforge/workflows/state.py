"""Typed state for the initial article workflow skeleton."""

from typing import TypedDict

from contentforge.schemas import ArticleRequest, WorkflowReceipt


class ArticleWorkflowState(TypedDict, total=False):
    """Minimal request and result state for the Phase 1 graph."""

    request: ArticleRequest
    receipt: WorkflowReceipt
