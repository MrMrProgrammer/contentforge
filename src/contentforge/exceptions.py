"""Package exceptions exposed by ContentForge."""


class ContentForgeError(Exception):
    """Base exception for ContentForge errors."""


class ConfigurationError(ContentForgeError):
    """Raised when configuration cannot be loaded or resolved."""


class ProviderIntegrationError(ContentForgeError):
    """Raised when an integration cannot construct the requested model."""


class WorkflowBudgetExceeded(ContentForgeError):
    """Raised when an execution budget prevents a required agent call."""


class SearchIntegrationError(ContentForgeError):
    """Raised when an optional search SDK integration cannot be initialized."""
