# ContentForge

ContentForge is an extensible Python package for producing researched, structured articles through a bounded multi-agent workflow. It is designed as a reusable library for Python applications, not as a web application or a generic agent framework.

## Goals

- Coordinate research, planning, writing, and review for useful, evidence-aware articles.
- Keep agent execution, workflow decisions, domain contracts, and application integrations separate.
- Support multiple LLM provider integrations and named provider instances, including configurable custom API endpoints.
- Make async execution, structured outputs, testability, and bounded autonomy core design constraints.

## Architecture at a glance

PydanticAI will run the specialized agents and validate their outputs. LangGraph will manage workflow state, node transitions, conditional routing, bounded retry/revision cycles, and checkpoint integration. Pydantic v2 models will define requests, agent contracts, article data, and validated configuration. Provider integrations describe SDK/API compatibility; named provider instances hold connection settings such as credentials and `base_url`. Multiple instances may use the same integration with different endpoints. ContentForge will own article-domain behavior; it will not duplicate framework features.

The workflow is Research → Planning → Writing → Review → Quality checks. Reviewer decisions and deterministic quality findings route to approval, targeted revision, or focused additional research, subject to finite budgets. LangGraph makes routing decisions; there is no LLM-based orchestrator agent. Named article profiles can provide audience, style, topic, length, and SEO requirements. Search remains an injected optional capability.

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

When `base_url` is omitted, the selected integration should use its SDK's default endpoint where supported. When provided, a custom URL must be passed through that integration to the underlying SDK. Support for custom URLs and OpenAI-compatible APIs varies by integration; see [Architecture](docs/ARCHITECTURE.md) for the compatibility rule. Credentials must resolve from environment variables or another secure source and must never be committed. Workflow limits can be configured independently:

```yaml
workflow:
  max_agent_calls: 16
  max_research_passes: 2
  max_revision_passes: 2
  max_tool_calls_per_agent: 5
  max_results_per_search: 10
  per_agent_timeout_seconds: 120
  workflow_timeout_seconds: 600
```

`load_config` validates these values. Pass `config.workflow` to `generate_article` to use them.

OpenAI and Anthropic use separate optional PydanticAI SDK extras: install `contentforge[openai]` or `contentforge[anthropic]` for the provider you configure. Both adapters forward a configured `base_url` through their SDK provider; custom endpoints must implement the selected provider's API contract. Install `contentforge[search-tavily]` separately to use the optional research adapter.

## Profiles, quality, and search

Profiles keep publication requirements separate from article requests and provider connection settings. This YAML is illustrative and not a stable API contract:

```yaml
profiles:
  public_guide:
    name: public_guide
    audience: General readers
    tone: Clear and practical
    required_topics: [maintenance]
    excluded_topics: [unverified medical advice]
    target_word_count: 900
    seo:
      primary_keyword: urban gardens
      secondary_keywords: [pollinators, native plants]
```

An `ArticleRequest` may select `profile: public_guide`; `generate_article` receives configured profiles through its `profiles` mapping. The post-review quality report checks evidence references and coverage, outline completion, profile topics and target length, and requested SEO metadata and keywords. These checks do not prove source truth or independence. An injected search implementation is required by the current workflow API; it may be a host adapter or the optional Tavily adapter. Install that SDK with `pip install -e ".[search-tavily]"` (combine with `dev` for development). No network search or SDK dependency is required for core tests.

## Technology

- Python 3.11+
- PydanticAI, LangGraph, and Pydantic v2
- YAML configuration parsed and validated with Pydantic v2
- Async-first APIs; standard-library logging
- pytest, pytest-asyncio, Ruff, and mypy for development

## Status

**Phase 5 production readiness in progress.** The package includes validated request, research, outline, draft, review, profile, SEO, and quality-report contracts; four PydanticAI agents; OpenAI and Anthropic SDK integrations with per-instance endpoint support; an injected search capability with an optional Tavily adapter; and a bounded LangGraph workflow with conditional review and quality routing. English and Persian flows are covered by fake-model tests. Checkpointing and provider/search SDK dependencies are optional. Human review policy is not implemented. See [evaluation guidance](docs/EVALUATION.md) and the [release checklist](docs/RELEASE.md).

## Runnable example

See [`examples/generate_article.py`](examples/generate_article.py) and [its sample configuration](examples/contentforge.yaml.example) for the current API. Install `contentforge[openai,search-tavily]`, set the required environment variables, replace the sample model name with one supported by your endpoint, and run the script with a topic argument.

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

See [Development](docs/DEVELOPMENT.md), [Architecture](docs/ARCHITECTURE.md), the [evaluation guide](docs/EVALUATION.md), the [release checklist](docs/RELEASE.md), and the [Roadmap](docs/ROADMAP.md). Once release prerequisites are met, `./scripts/publish_pypi.sh` builds, validates, and uploads directly to PyPI.

The runnable integration example is in [`examples/`](examples/). Set provider model names and provide `OPENAI_API_KEY` and `TAVILY_API_KEY` before running it. It makes provider and search requests that may be billable.

```bash
python -m pip install -e ".[openai,search-tavily]"
export OPENAI_API_KEY="..."
export TAVILY_API_KEY="..."
python examples/generate_article.py examples/contentforge.yaml.example \
  "How urban gardens support biodiversity"
```

## License

No license has been selected. The package is not currently offered under an open-source license; see [DECISIONS.md](docs/DECISIONS.md).
