"""ContentForge article generation package foundation."""

from contentforge.config import (
    AgentConfig,
    ContentForgeConfig,
    ProviderInstanceConfig,
    WorkflowBudget,
    load_config,
)
from contentforge.schemas import ArticleProfile, ArticleRequest, WorkflowReceipt

__version__ = "0.1.0"

__all__ = [
    "AgentConfig",
    "ArticleProfile",
    "ArticleRequest",
    "ContentForgeConfig",
    "ProviderInstanceConfig",
    "WorkflowBudget",
    "WorkflowReceipt",
    "load_config",
]
