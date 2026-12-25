"""Explicit input contracts passed to the specialized agents."""

from pydantic import BaseModel, ConfigDict

from contentforge.schemas.article import ArticleDraft, ArticleOutline
from contentforge.schemas.profiles import ArticleProfile
from contentforge.schemas.request import ArticleRequest
from contentforge.schemas.research import ResearchReport


class ResearchInput(BaseModel):
    """Research task derived from the caller's article request."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request: ArticleRequest
    focus_questions: tuple[str, ...] = ()
    profile: ArticleProfile | None = None


class PlanningInput(BaseModel):
    """Planning context limited to the request and its research report."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request: ArticleRequest
    research: ResearchReport
    profile: ArticleProfile | None = None


class WritingInput(BaseModel):
    """Writing context containing the outline and its research evidence."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request: ArticleRequest
    outline: ArticleOutline
    research: ResearchReport
    profile: ArticleProfile | None = None
    revision_notes: tuple[str, ...] = ()


class ReviewingInput(BaseModel):
    """Review context containing a draft and the evidence it should reflect."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request: ArticleRequest
    outline: ArticleOutline
    research: ResearchReport
    draft: ArticleDraft
    profile: ArticleProfile | None = None
