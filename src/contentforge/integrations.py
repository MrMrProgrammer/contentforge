"""Provider integration contracts and the optional OpenAI SDK integration."""

from __future__ import annotations

from typing import Protocol

from pydantic_ai.models import Model

from contentforge.config import ProviderInstanceConfig
from contentforge.exceptions import ProviderIntegrationError


class ProviderIntegration(Protocol):
    """Small construction contract for a PydanticAI-compatible integration."""

    name: str
    supports_custom_base_url: bool

    def create_model(
        self,
        *,
        provider: ProviderInstanceConfig,
        model_name: str,
    ) -> Model:
        """Build a PydanticAI model using this integration and provider instance."""


class OpenAIIntegration:
    """PydanticAI OpenAI integration with per-instance endpoint support."""

    name = "openai"
    supports_custom_base_url = True

    def create_model(
        self,
        *,
        provider: ProviderInstanceConfig,
        model_name: str,
    ) -> Model:
        """Create an OpenAI model without making provider SDKs core dependencies."""
        try:
            from pydantic_ai.models.openai import OpenAIChatModel
            from pydantic_ai.providers.openai import OpenAIProvider
        except ImportError as exc:
            raise ProviderIntegrationError(
                "OpenAI integration requires the optional 'openai' extra: "
                "install contentforge[openai]."
            ) from exc

        if provider.api_key is None:
            raise ProviderIntegrationError(
                "OpenAI integration requires an api_key resolved from environment "
                "or a secure configuration source."
            )
        provider_kwargs: dict[str, str] = {
            "api_key": provider.api_key.get_secret_value()
        }
        if provider.base_url is not None:
            provider_kwargs["base_url"] = str(provider.base_url)
        sdk_provider = OpenAIProvider(**provider_kwargs)
        return OpenAIChatModel(model_name, provider=sdk_provider)


class AnthropicIntegration:
    """PydanticAI Anthropic integration with per-instance endpoint support."""

    name = "anthropic"
    supports_custom_base_url = True

    def create_model(
        self,
        *,
        provider: ProviderInstanceConfig,
        model_name: str,
    ) -> Model:
        """Create an Anthropic model without making its SDK a core dependency."""
        try:
            from pydantic_ai.models.anthropic import AnthropicModel
            from pydantic_ai.providers.anthropic import AnthropicProvider
        except ImportError as exc:
            raise ProviderIntegrationError(
                "Anthropic integration requires the optional 'anthropic' extra: "
                "install contentforge[anthropic]."
            ) from exc

        if provider.api_key is None:
            raise ProviderIntegrationError(
                "Anthropic integration requires an api_key resolved from environment "
                "or a secure configuration source."
            )
        provider_kwargs: dict[str, str] = {
            "api_key": provider.api_key.get_secret_value()
        }
        if provider.base_url is not None:
            provider_kwargs["base_url"] = str(provider.base_url)
        sdk_provider = AnthropicProvider(**provider_kwargs)
        return AnthropicModel(model_name, provider=sdk_provider)


def create_model(
    *,
    provider: ProviderInstanceConfig,
    model_name: str,
    integration: ProviderIntegration,
) -> Model:
    """Build a model while enforcing integration identity and URL capability."""
    if provider.integration != integration.name:
        raise ProviderIntegrationError(
            f"Provider instance uses integration {provider.integration!r}, but "
            f"{integration.name!r} was supplied."
        )
    if provider.base_url is not None and not integration.supports_custom_base_url:
        raise ProviderIntegrationError(
            f"Integration {integration.name!r} does not support a custom base_url."
        )
    return integration.create_model(provider=provider, model_name=model_name)
