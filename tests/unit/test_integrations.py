"""Provider integration and PydanticAI agent construction tests."""

import pytest
from pydantic import BaseModel
from pydantic_ai.models import Model
from pydantic_ai.models.test import TestModel

from contentforge.agents import create_configured_agent
from contentforge.config import ContentForgeConfig, ProviderInstanceConfig
from contentforge.exceptions import ProviderIntegrationError
from contentforge.integrations import ProviderIntegration, create_model


class CapturingIntegration:
    """Fake integration used to test endpoint forwarding without network access."""

    name = "openai"
    supports_custom_base_url = True

    def __init__(self) -> None:
        self.provider: ProviderInstanceConfig | None = None
        self.model_name: str | None = None

    def create_model(
        self,
        *,
        provider: ProviderInstanceConfig,
        model_name: str,
    ) -> Model:
        self.provider = provider
        self.model_name = model_name
        return TestModel()


class NoCustomUrlIntegration(CapturingIntegration):
    """Fake integration that advertises no endpoint override support."""

    name = "other"
    supports_custom_base_url = False


def test_custom_base_url_reaches_selected_integration() -> None:
    provider = ProviderInstanceConfig(
        integration="openai",
        api_key="gateway-secret",
        base_url="http://localhost:8000/v1",
    )
    integration = CapturingIntegration()

    model = create_model(
        provider=provider,
        model_name="local-model",
        integration=integration,
    )

    assert isinstance(model, TestModel)
    assert integration.provider is provider
    assert str(integration.provider.base_url) == "http://localhost:8000/v1"
    assert integration.model_name == "local-model"


def test_omitted_base_url_is_left_to_integration_default() -> None:
    provider = ProviderInstanceConfig(integration="openai")
    integration = CapturingIntegration()

    create_model(provider=provider, model_name="model-x", integration=integration)

    assert integration.provider is provider
    assert integration.provider.base_url is None


def test_unsupported_custom_base_url_fails_clearly() -> None:
    provider = ProviderInstanceConfig(
        integration="other",
        base_url="https://gateway.example.test/v1",
    )

    with pytest.raises(ProviderIntegrationError, match="does not support"):
        create_model(
            provider=provider,
            model_name="model-x",
            integration=NoCustomUrlIntegration(),
        )


@pytest.mark.asyncio
async def test_configured_agent_uses_agent_model_and_injected_fake() -> None:
    class Result(BaseModel):
        value: str

    config = ContentForgeConfig.model_validate(
        {
            "providers": {"gateway": {"integration": "openai"}},
            "agents": {
                "writer": {
                    "provider": "gateway",
                    "model": "writer-model",
                    "instructions": "Return a small result.",
                }
            },
        }
    )
    integration: ProviderIntegration = CapturingIntegration()

    agent = create_configured_agent(
        config,
        "writer",
        integration=integration,
        output_type=Result,
        deps_type=object,
    )

    assert agent.model.model_name == "test"
    assert isinstance(integration, CapturingIntegration)
    assert integration.model_name == "writer-model"
    result = await agent.run("Create a small structured result.")
    assert isinstance(result.output, Result)
