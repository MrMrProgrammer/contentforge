"""Run one ContentForge article workflow with configured providers and Tavily."""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

from contentforge.agents import build_article_agents
from contentforge.config import load_config
from contentforge.integrations import AnthropicIntegration, OpenAIIntegration
from contentforge.schemas import ArticleRequest
from contentforge.tools import TavilyResearchSearch
from contentforge.workflows import generate_article


async def main(config_path: Path, topic: str, language: str) -> None:
    config = load_config(config_path)
    agents = build_article_agents(
        config,
        integrations={
            "openai": OpenAIIntegration(),
            "anthropic": AnthropicIntegration(),
        },
    )
    search_key = os.environ.get("TAVILY_API_KEY")
    if not search_key:
        raise SystemExit("Set TAVILY_API_KEY to run the example search adapter.")
    search = TavilyResearchSearch(api_key=search_key)
    request = ArticleRequest(
        topic=topic,
        language=language,
        profile="public_guide" if "public_guide" in config.profiles else None,
    )
    try:
        result = await generate_article(
            request,
            agents=agents,
            search=search,
            budget=config.workflow,
            profiles=config.profiles,
        )
    finally:
        await search.aclose()
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("topic")
    parser.add_argument("--language", default="en")
    arguments = parser.parse_args()
    asyncio.run(main(arguments.config, arguments.topic, arguments.language))
