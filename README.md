# ContentForge

ContentForge is an extensible Python package for producing researched, structured articles through a bounded multi-agent workflow. It is designed as a reusable library for Python applications, not as a web application or a generic agent framework.

## Goals

- Coordinate research, planning, writing, and review for useful, evidence-aware articles.
- Keep agent execution, workflow decisions, domain contracts, and application integrations separate.
- Support multiple LLM provider integrations and named provider instances, including configurable custom API endpoints.
- Make async execution, structured outputs, testability, and bounded autonomy core design constraints.

## Architecture at a glance

PydanticAI will run the specialized agents and validate their outputs. LangGraph will manage workflow state, node transitions, conditional routing, bounded retry/revision cycles, and checkpoint integration. Pydantic v2 models will define requests, agent contracts, article data, and validated configuration. Provider integrations describe SDK/API compatibility; named provider instances hold connection settings such as credentials and `base_url`. Multiple instances may use the same integration with different endpoints. ContentForge will own article-domain behavior; it will not duplicate framework features.

The implemented workflow is Research → Planning → Writing → Review. The Reviewer returns an `approved`, `revise`, or `research_more` recommendation, but the current linear graph returns that review without routing or retrying. Phase 3 adds bounded conditional routing; LangGraph, not an LLM-based orchestrator agent, will make those routing decisions.

## Provider endpoints

Provider connection settings are separate from agent settings. Each agent selects a named provider instance and configures its own model. A provider instance selects an integration (the SDK or API compatibility used to communicate) and may set its own credentials and `base_url`. This allows multiple OpenAI integration instances to target the official API, an OpenAI-compatible gateway, or a self-hosted service.

The YAML below is illustrative and does not define a stable public API contract. The initial loader supports whole-value environment placeholders for credentials.

```yaml
providers:
  openai_official:
    integration: openai
    api_key: ${OPENAI_API_KEY}
    base_url: https://api.openai.com/v1

  custom_gateway:
    integration: openai
    api_key: ${GATEWAY_API_KEY}
    base_url: https://llm.example.com/v1

  local_llm:
    integration: openai
    api_key: ${LOCAL_LLM_API_KEY}
    base_url: http://localhost:8000/v1

agents:
  researcher:
    provider: custom_gateway
    model: some-model-name

  writer:
    provider: openai_official
    model: some-model-name
```

When `base_url` is omitted, the selected integration should use its SDK's default endpoint where supported. When provided, a custom URL must be passed through that integration to the underlying SDK. Support for custom URLs and OpenAI-compatible APIs varies by integration; see [Architecture](docs/ARCHITECTURE.md) for the compatibility rule. Credentials must resolve from environment variables or another secure source and must never be committed.

## Technology

- Python 3.11+
- PydanticAI, LangGraph, and Pydantic v2
- YAML configuration parsed and validated with Pydantic v2
- Async-first APIs; standard-library logging
- pytest, pytest-asyncio, Ruff, and mypy for development

## Status

**Article generation foundation.** The package now includes validated request, research, outline, draft, and review contracts; four PydanticAI role agents; YAML provider configuration; an injected research-search capability; and a linear LangGraph workflow through review. Agent instructions support English and Persian. Conditional review routing, revision/research loops, and built-in search integrations are not implemented yet.

## Planned usage

The API below is illustrative and is not available in the current package. Names and signatures may change during implementation.

```python
# Planned API; not implemented yet.
from contentforge import ArticleRequest, ContentForge

engine = ContentForge.from_yaml("contentforge.yaml")
article = await engine.generate(
    ArticleRequest(topic="How urban gardens support biodiversity")
)
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy
pytest
```

See [Development](docs/DEVELOPMENT.md), [Architecture](docs/ARCHITECTURE.md), and the [Roadmap](docs/ROADMAP.md).

## License

No license has been selected. The package is not currently offered under an open-source license; see [DECISIONS.md](docs/DECISIONS.md).
