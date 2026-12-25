"""Writer agent that drafts from an outline and research evidence."""

from pydantic_ai import Agent
from pydantic_ai.models import Model

from contentforge.schemas import ArticleDraft

_BASE_INSTRUCTIONS = """You are the Writer for ContentForge.
Write the article from the supplied outline, research report, and optional article
profile. Follow the requested language, audience, tone, style, and target length.
Ground factual statements in the supplied research and attach evidence identifiers
to the relevant sections. Do not invent
citations, sources, or factual support. Preserve uncertainty when the evidence is
incomplete."""


def build_writer_agent(
    *,
    model: Model,
    instructions: str = "",
) -> Agent[object, ArticleDraft]:
    """Build a PydanticAI writer with no undeclared external dependencies."""
    return Agent(
        model=model,
        output_type=ArticleDraft,
        deps_type=object,
        instructions=f"{_BASE_INSTRUCTIONS}\n\n{instructions}".strip(),
    )
