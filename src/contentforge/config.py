"""YAML configuration models and loading helpers."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    model_validator,
)

from contentforge.exceptions import ConfigurationError
from contentforge.schemas.profiles import ArticleProfile

_ENV_PATTERN = re.compile(r"^\$\{([A-Za-z_][A-Za-z0-9_]*)\}$")


class ProviderInstanceConfig(BaseModel):
    """Connection settings for one named instance of a provider integration."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    integration: str = Field(min_length=1)
    api_key: SecretStr | None = None
    base_url: AnyHttpUrl | None = None


class AgentConfig(BaseModel):
    """Model selection and instructions for one agent role."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    instructions: str = ""


class WorkflowBudget(BaseModel):
    """Finite execution limits for one article workflow run."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_agent_calls: int = Field(default=16, ge=4)
    max_research_passes: int = Field(default=2, ge=1)
    max_revision_passes: int = Field(default=2, ge=0)
    max_requests_per_agent: int = Field(default=4, ge=1)
    max_tool_calls_per_agent: int = Field(default=5, ge=1)
    max_results_per_search: int = Field(default=10, ge=1, le=100)
    max_total_tokens: int | None = Field(default=None, gt=0)
    per_agent_timeout_seconds: float = Field(default=120.0, gt=0)
    workflow_timeout_seconds: float = Field(default=600.0, gt=0)


class ContentForgeConfig(BaseModel):
    """Validated package configuration with distinct provider and agent settings."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    providers: dict[str, ProviderInstanceConfig]
    agents: dict[str, AgentConfig]
    profiles: dict[str, ArticleProfile] = Field(default_factory=dict)
    workflow: WorkflowBudget = Field(default_factory=WorkflowBudget)

    @model_validator(mode="after")
    def validate_provider_references(self) -> ContentForgeConfig:
        """Ensure each agent selects a configured provider instance."""
        for agent_name, agent in self.agents.items():
            if agent.provider not in self.providers:
                raise ValueError(
                    f"Agent {agent_name!r} references unknown provider instance "
                    f"{agent.provider!r}."
                )
        for profile_key, profile in self.profiles.items():
            if profile_key != profile.name:
                raise ValueError(
                    f"Article profile key {profile_key!r} must match its name "
                    f"{profile.name!r}."
                )
        return self


def load_config(
    path: str | Path,
    *,
    environ: Mapping[str, str] | None = None,
) -> ContentForgeConfig:
    """Load YAML config and resolve whole-value ``${ENV_VAR}`` placeholders.

    Environment resolution is explicit at this boundary. A caller can pass a
    mapping for tests or secure configuration adapters; by default process
    environment variables are used. Missing variables fail with a named error.
    """
    config_path = Path(path)
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigurationError(f"Could not read config file {config_path}.") from exc
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid YAML in config file {config_path}.") from exc

    if not isinstance(raw, dict):
        raise ConfigurationError("The YAML configuration root must be a mapping.")

    _require_secret_placeholders(raw)
    resolved = _resolve_environment_values(
        raw, os.environ if environ is None else environ
    )
    return ContentForgeConfig.model_validate(resolved)


def _resolve_environment_values(
    value: Any,
    environ: Mapping[str, str],
) -> Any:
    if isinstance(value, dict):
        return {
            key: _resolve_environment_values(item, environ)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_resolve_environment_values(item, environ) for item in value]
    if isinstance(value, str):
        match = _ENV_PATTERN.fullmatch(value)
        if match is not None:
            variable_name = match.group(1)
            if variable_name not in environ:
                raise ConfigurationError(
                    f"Environment variable {variable_name!r} is required by config."
                )
            return environ[variable_name]
    return value


def _require_secret_placeholders(raw: dict[str, Any]) -> None:
    providers = raw.get("providers", {})
    if not isinstance(providers, dict):
        return
    for provider_name, provider_config in providers.items():
        if not isinstance(provider_config, dict):
            continue
        api_key = provider_config.get("api_key")
        if api_key is not None and (
            not isinstance(api_key, str) or _ENV_PATTERN.fullmatch(api_key) is None
        ):
            raise ConfigurationError(
                f"Provider instance {provider_name!r} must use a whole-value "
                "${ENV_VAR} placeholder for api_key in YAML; provide credentials "
                "through the environment or a secure configuration source."
            )
