"""Typed state for the linear article workflow."""

from typing import TypedDict

from contentforge.schemas import (
    ArticleDraft,
    ArticleOutline,
    ArticleRequest,
    ResearchReport,
    ReviewReport,
)


class ArticleWorkflowState(TypedDict, total=False):
    """Artifacts passed forward between article workflow nodes."""

    request: ArticleRequest
    research: ResearchReport
    outline: ArticleOutline
    draft: ArticleDraft
    review: ReviewReport
