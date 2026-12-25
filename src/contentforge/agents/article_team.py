"""Composition of the four initial article agents."""

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic_ai import Agent

from contentforge.agents.factory import create_configured_agent
from contentforge.agents.researcher import (
    ResearchDependencies,
    build_researcher_agent,
)
from contentforge.config import ContentForgeConfig
from contentforge.exceptions import ProviderIntegrationError
from contentforge.integrations import ProviderIntegration, create_model
from contentforge.schemas import (
    ArticleDraft,
    ArticleOutline,
    ResearchReport,
    ReviewReport,
)


@dataclass(frozen=True)
class ArticleAgents:
    """The role-specific agents used by the initial linear article workflow."""

    researcher: Agent[ResearchDependencies, ResearchReport]
    planner: Agent[object, ArticleOutline]
    writer: Agent[object, ArticleDraft]
    reviewer: Agent[object, ReviewReport]


def build_article_agents(
    config: ContentForgeConfig,
    *,
    integrations: Mapping[str, ProviderIntegration],
) -> ArticleAgents:
    """Build all four agents from configured provider instances and models.

    ``integrations`` is supplied by the host and keyed by each configured
    integration name. It is an explicit construction input, not a global registry.
    """
    required_names = ("researcher", "planner", "writer", "reviewer")
    missing = [name for name in required_names if name not in config.agents]
    if missing:
        raise ValueError(f"Missing agent configuration(s): {', '.join(missing)}.")

    researcher_config = config.agents["researcher"]
    researcher_provider = config.providers[researcher_config.provider]
    researcher_integration = _integration_for(
        researcher_provider.integration, integrations
    )
    researcher_model = create_model(
        provider=researcher_provider,
        model_name=researcher_config.model,
        integration=researcher_integration,
    )
    researcher = build_researcher_agent(
        model=researcher_model,
        instructions=researcher_config.instructions,
    )

    def integration_for_agent(agent_name: str) -> ProviderIntegration:
        agent_config = config.agents[agent_name]
        provider = config.providers[agent_config.provider]
        return _integration_for(provider.integration, integrations)

    return ArticleAgents(
        researcher=researcher,
        planner=create_configured_agent(
            config,
            "planner",
            integration=integration_for_agent("planner"),
            output_type=ArticleOutline,
            deps_type=object,
        ),
        writer=create_configured_agent(
            config,
            "writer",
            integration=integration_for_agent("writer"),
            output_type=ArticleDraft,
            deps_type=object,
        ),
        reviewer=create_configured_agent(
            config,
            "reviewer",
            integration=integration_for_agent("reviewer"),
            output_type=ReviewReport,
            deps_type=object,
        ),
    )


def _integration_for(
    integration_name: str,
    integrations: Mapping[str, ProviderIntegration],
) -> ProviderIntegration:
    try:
        return integrations[integration_name]
    except KeyError as exc:
        raise ProviderIntegrationError(
            f"No provider integration was supplied for {integration_name!r}."
        ) from exc
