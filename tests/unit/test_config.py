"""Configuration parsing and provider/agent separation tests."""

import pytest
from pydantic import ValidationError

from contentforge.config import ContentForgeConfig, load_config
from contentforge.exceptions import ConfigurationError


def test_load_config_resolves_secret_and_preserves_distinct_instances(tmp_path) -> None:
    path = tmp_path / "contentforge.yaml"
    path.write_text(
        """providers:
  official:
    integration: openai
    api_key: ${OFFICIAL_KEY}
  gateway:
    integration: openai
    api_key: ${GATEWAY_KEY}
    base_url: https://llm.example.test/v1
agents:
  researcher:
    provider: gateway
    model: research-model
  writer:
    provider: official
    model: writing-model
""",
        encoding="utf-8",
    )

    config = load_config(
        path,
        environ={"OFFICIAL_KEY": "secret-official", "GATEWAY_KEY": "secret-gateway"},
    )

    assert config.providers["official"].base_url is None
    assert str(config.providers["gateway"].base_url) == "https://llm.example.test/v1"
    assert config.providers["gateway"].api_key.get_secret_value() == "secret-gateway"
    assert config.agents["researcher"].provider == "gateway"
    assert config.agents["researcher"].model == "research-model"
    assert config.agents["writer"].model == "writing-model"


def test_load_config_fails_when_secret_is_missing(tmp_path) -> None:
    path = tmp_path / "contentforge.yaml"
    path.write_text(
        "providers: {gateway: {integration: openai, api_key: '${MISSING_KEY}'}}\n"
        "agents: {writer: {provider: gateway, model: test-model}}\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigurationError, match="MISSING_KEY"):
        load_config(path, environ={})


def test_config_rejects_unknown_provider_reference() -> None:
    with pytest.raises(ValidationError, match="unknown provider instance"):
        ContentForgeConfig.model_validate(
            {
                "providers": {"available": {"integration": "openai"}},
                "agents": {"writer": {"provider": "missing", "model": "model-x"}},
            }
        )


def test_load_config_rejects_literal_api_key_in_yaml(tmp_path) -> None:
    path = tmp_path / "contentforge.yaml"
    path.write_text(
        "providers: {gateway: {integration: openai, api_key: plaintext-secret}}\n"
        "agents: {writer: {provider: gateway, model: test-model}}\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigurationError, match="placeholder for api_key"):
        load_config(path, environ={})


def test_workflow_budgets_are_loaded_from_yaml(tmp_path) -> None:
    path = tmp_path / "contentforge.yaml"
    path.write_text(
        "providers: {gateway: {integration: openai, api_key: '${API_KEY}'}}\n"
        "agents: {writer: {provider: gateway, model: test-model}}\n"
        "workflow: {max_agent_calls: 8, max_revision_passes: 3}\n",
        encoding="utf-8",
    )

    config = load_config(path, environ={"API_KEY": "test-key"})

    assert config.workflow.max_agent_calls == 8
    assert config.workflow.max_revision_passes == 3
