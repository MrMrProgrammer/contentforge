"""Optional SDK-level checks for OpenAI endpoint construction."""

import pytest

from contentforge.config import ProviderInstanceConfig
from contentforge.integrations import AnthropicIntegration, OpenAIIntegration

pytest.importorskip("openai")


def test_openai_integration_forwards_custom_base_url() -> None:
    model = OpenAIIntegration().create_model(
        provider=ProviderInstanceConfig(
            integration="openai",
            api_key="test-key",
            base_url="http://localhost:8000/v1",
        ),
        model_name="local-model",
    )

    assert str(model.provider.base_url).rstrip("/") == "http://localhost:8000/v1"


def test_openai_integration_uses_sdk_default_base_url() -> None:
    model = OpenAIIntegration().create_model(
        provider=ProviderInstanceConfig(integration="openai", api_key="test-key"),
        model_name="official-model",
    )

    assert str(model.provider.base_url).rstrip("/") == "https://api.openai.com/v1"


def test_anthropic_integration_forwards_custom_base_url() -> None:
    pytest.importorskip("anthropic")
    model = AnthropicIntegration().create_model(
        provider=ProviderInstanceConfig(
            integration="anthropic",
            api_key="test-key",
            base_url="http://localhost:9000/v1",
        ),
        model_name="local-claude-compatible-model",
    )

    assert str(model.provider.base_url).rstrip("/") == "http://localhost:9000/v1"


def test_anthropic_integration_uses_sdk_default_base_url() -> None:
    pytest.importorskip("anthropic")
    model = AnthropicIntegration().create_model(
        provider=ProviderInstanceConfig(integration="anthropic", api_key="test-key"),
        model_name="claude-model",
    )

    assert str(model.provider.base_url).rstrip("/") == "https://api.anthropic.com"
