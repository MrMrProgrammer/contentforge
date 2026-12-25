"""Reviewer agent for support, completeness, clarity, and writing quality."""

from pydantic_ai import Agent
from pydantic_ai.models import Model

from contentforge.schemas import ReviewReport

_BASE_INSTRUCTIONS = """You are the Reviewer for ContentForge.
Compare the draft with its outline and research. Assess factual support,
completeness, clarity, writing quality, and profile requirements. Identify
unsupported claims and specific issues. Choose exactly one recommendation:
approved, revise, or research_more. Use research_more when important factual
support is missing; use revise for fixable draft problems; approve only when the
article is adequately supported and meets its objective. Review content in
English or Persian as
requested, and return a structured report."""


def build_reviewer_agent(
    *,
    model: Model,
    instructions: str = "",
) -> Agent[object, ReviewReport]:
    """Build a PydanticAI reviewer with no undeclared external dependencies."""
    return Agent(
        model=model,
        output_type=ReviewReport,
        deps_type=object,
        instructions=f"{_BASE_INSTRUCTIONS}\n\n{instructions}".strip(),
    )
