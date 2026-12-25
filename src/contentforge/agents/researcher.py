"""Researcher agent and its explicitly injected search dependency."""

from __future__ import annotations

from typing import Protocol, cast

from pydantic_ai import Agent, RunContext
from pydantic_ai.models import Model

from contentforge.schemas import ResearchReport, ResearchSource


class ResearchSearch(Protocol):
    """Search capability supplied by the host application."""

    async def search(self, query: str, *, limit: int) -> list[ResearchSource]:
        """Return sources relevant to a query without generating article prose."""


class ResearchDependencies:
    """Dependencies available only to the Researcher agent."""

    def __init__(
        self,
        search: ResearchSearch,
        *,
        max_results_per_search: int = 10,
    ) -> None:
        self.search = search
        self.max_results_per_search = max_results_per_search


_BASE_INSTRUCTIONS = """You are the Researcher for ContentForge.
Research the topic using the provided search tool. Return a structured report with
source metadata, evidence-backed findings, and unresolved questions. Do not invent
sources, URLs, or evidence. If evidence is weak or unavailable, state that in
limitations and unresolved_questions. Address any provided focus questions, and follow
the language requested in the input for findings and report text while retaining
source titles as published."""


def build_researcher_agent(
    *,
    model: Model,
    instructions: str = "",
) -> Agent[ResearchDependencies, ResearchReport]:
    """Build a PydanticAI researcher with an explicitly supplied search tool."""
    agent = Agent(
        model=model,
        output_type=ResearchReport,
        deps_type=ResearchDependencies,
        instructions=f"{_BASE_INSTRUCTIONS}\n\n{instructions}".strip(),
    )

    @agent.tool  # type: ignore[untyped-decorator]
    async def search_sources(
        ctx: RunContext[ResearchDependencies],
        query: str,
        limit: int = 5,
    ) -> list[ResearchSource]:
        """Search the explicitly injected source provider."""
        bounded_limit = min(max(limit, 1), ctx.deps.max_results_per_search)
        results = await ctx.deps.search.search(query, limit=bounded_limit)
        return cast(list[ResearchSource], results[:bounded_limit])

    return agent
