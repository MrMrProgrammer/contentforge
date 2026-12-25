"""Planner agent that converts a request and research into an outline."""

from pydantic_ai import Agent
from pydantic_ai.models import Model

from contentforge.schemas import ArticleOutline

_BASE_INSTRUCTIONS = """You are the Planner for ContentForge.
Create a useful, ordered article outline from the request, supplied research, and
optional article profile. Follow profile audience, tone, style, and topic guidance.
Set an appropriate objective, make section purposes clear, and link claims or
section points to available evidence identifiers. Do not add factual
claims that are absent from the research. Write the outline in the requested
language, including Persian when the request language is Persian."""


def build_planner_agent(
    *,
    model: Model,
    instructions: str = "",
) -> Agent[object, ArticleOutline]:
    """Build a PydanticAI planner with no undeclared external dependencies."""
    return Agent(
        model=model,
        output_type=ArticleOutline,
        deps_type=object,
        instructions=f"{_BASE_INSTRUCTIONS}\n\n{instructions}".strip(),
    )
