"""PydanticAI agent construction from explicit models and configuration."""

from typing import TypeVar

from pydantic_ai import Agent
from pydantic_ai.models import Model

from contentforge.config import AgentConfig, ContentForgeConfig
from contentforge.integrations import ProviderIntegration, create_model

DepsT = TypeVar("DepsT")
OutputT = TypeVar("OutputT")


def create_agent(
    agent_config: AgentConfig,
    *,
    model: Model,
    output_type: type[OutputT],
    deps_type: type[DepsT],
) -> Agent[DepsT, OutputT]:
    """Create a native PydanticAI agent with an explicitly injected model."""
    return Agent(
        model=model,
        output_type=output_type,
        instructions=agent_config.instructions,
        deps_type=deps_type,
    )


def create_configured_agent(
    config: ContentForgeConfig,
    agent_name: str,
    *,
    integration: ProviderIntegration,
    output_type: type[OutputT],
    deps_type: type[DepsT],
) -> Agent[DepsT, OutputT]:
    """Build an agent from config through an injected provider integration."""
    try:
        agent_config = config.agents[agent_name]
    except KeyError as exc:
        raise ValueError(f"Unknown agent configuration {agent_name!r}.") from exc
    provider_config = config.providers[agent_config.provider]
    model = create_model(
        provider=provider_config,
        model_name=agent_config.model,
        integration=integration,
    )
    return create_agent(
        agent_config,
        model=model,
        output_type=output_type,
        deps_type=deps_type,
    )
