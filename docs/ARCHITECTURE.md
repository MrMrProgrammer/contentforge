# Architecture

## Scope and shape

ContentForge is an independent, framework-agnostic Python library for the article domain. Its first product is one article-generation workflow with four focused agents. The package does not own an HTTP server, user interface, credentials, or a required persistence service. A host application can embed it and supply integrations.

```mermaid
flowchart LR
    Host[Python application] --> API[ContentForge API and config]
    API --> Graph[LangGraph article workflow]
    Graph --> R[Researcher]
    Graph --> P[Planner]
    Graph --> W[Writer]
    Graph --> V[Reviewer]
    R -->|validated report| Graph
    P -->|validated outline| Graph
    W -->|validated draft| Graph
    V -->|validated review| Graph
    R --> PA[PydanticAI runtime]
    P --> PA
    W --> PA
    V --> PA
    API --> Instance[Named provider instance settings]
    Instance --> Integration[Selected provider integration / SDK]
    Integration --> Endpoint[Official or custom API endpoint]
    Agents[Agent configuration: provider reference and model] --> PA
```

## Responsibilities

- **PydanticAI** creates and runs specialized agents, applies instructions, receives explicitly supplied dependencies and tools, communicates with configured LLM models, and validates structured results.
- **LangGraph** defines and executes the workflow graph, owns shared execution state and transitions, evaluates conditional routes, bounds revision/research loops, and connects to checkpointing when configured.
- **Pydantic v2** defines request/response and domain schemas, agent input/output contracts, and validated configuration values.
- **ContentForge** defines article-specific behavior: evidence and research reports, article outlines and drafts, review criteria, article profiles, SEO metadata, and export formats as they are implemented.
- **Host applications** choose how to provide credentials, run jobs, store results, expose APIs, and handle operational concerns.

These boundaries are deliberate: ContentForge does not reproduce PydanticAI's agent runtime or LangGraph's graph execution and state-transition facilities.

## Agent roles and data flow

The Researcher receives an article request and explicitly provided research tools, then returns a `ResearchReport` with sources, findings, evidence, and unresolved questions. The Planner receives the request and report and returns an `ArticleOutline`. The Writer receives the request, outline, and relevant evidence and returns an `ArticleDraft`. The Reviewer receives the draft and supporting context and returns a `ReviewReport` with findings and one decision: `approved`, `revise`, or `research_more`.

All handoffs use Pydantic models. Agents do not call each other. LangGraph invokes each node with the part of state it needs and merges the resulting updates into workflow state.

## Content profiles and quality gate

An article profile is named domain configuration for audience, tone, style, required and excluded topics, target length, and optional SEO requirements. Requests select a profile by name; the workflow passes that profile to research, planning, writing, and review while provider connection settings remain separate. The Writer can return SEO metadata on the draft.

After every review, a deterministic evaluator checks evidence identifiers and section coverage, outline headings, profile topic and target-length requirements, and requested SEO metadata and keyword presence. The evaluator surfaces Reviewer-reported unsupported claims. Findings prevent approval and use the bounded revision or research routes. These checks validate contracts and stated requirements, not source truth, independence, or accurate interpretation.

Research search is supplied through an async protocol. The optional Tavily adapter maps SDK results into the research source schema; host applications can inject another implementation. Its SDK extra is optional, and the core workflow/tests need no network access.

## Workflow and state

The graph runs research, planning, writing, review, and quality evaluation, then routes the combined review and quality result to finalization, targeted revision, focused additional research, or a bounded outcome. State retains the request, selected profile, current artifacts, counters, budget accounting, and trace identifiers. Pydantic artifacts are encoded as JSON-compatible dictionaries in graph state and validated at node boundaries so LangGraph checkpoints can persist them. Nodes return focused updates rather than mutate hidden global state.

Counters and execution budgets are explicit configuration. Every loop has a finite limit; exhausted limits produce a visible `budget_exhausted` result, never an implicit infinite retry. Agent calls are reserved in graph state before execution so a resumed failed call remains charged against the limit. Completed calls emit structured trace events, and failures log identifiers and exception metadata without prompt payloads. The detailed graph contract is in [WORKFLOW.md](WORKFLOW.md).

## Provider integrations, instances, and agent configuration

Keep three concepts distinct:

- A **provider integration** is the implementation or SDK compatibility used to communicate with an API (for example, the `openai` integration). It defines which connection options and capabilities are supported.
- A **provider instance** is a named configuration of one integration. It contains connection settings such as credentials, optional `base_url`, and any integration-specific settings. Two instances may share an integration while using different keys and endpoints.
- **Agent configuration** refers to a provider instance by name and supplies that agent's model name and agent-specific options. Model names are configurable per agent, not embedded in provider connection configuration.

Illustrative YAML (not an implemented API contract):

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

`base_url` is configurable per provider instance. If omitted, use the selected integration's SDK default where that integration supports such a default. If supplied, pass it through the selected integration to the underlying SDK using that SDK's supported configuration; do not silently discard it or replace the SDK with a ContentForge HTTP client. This is how one SDK integration can target the official endpoint, compatible gateways, proxies, aggregators, and self-hosted services. A custom URL does not imply that the remote service implements every provider feature or is fully compatible.

Do not assume every integration supports a configurable base URL or the OpenAI-compatible API shape. Capabilities and limitations must be documented per integration, including the accepted API/protocol, endpoint override behavior, required SDK extras, and any feature gaps. If an instance supplies `base_url` but its integration cannot apply endpoint overrides, reject that configuration clearly instead of ignoring it. Provider-specific SDK dependencies should remain optional where practical; use the SDK functionality rather than implementing a custom HTTP client or a second provider abstraction.

| Integration | API / SDK path | Custom `base_url` | Optional extra | Compatibility notes |
| --- | --- | --- | --- | --- |
| `openai` | PydanticAI OpenAI model/provider | Supported and forwarded | `openai` | Uses the OpenAI API contract; a gateway or self-hosted endpoint must implement the features used by the agent. |
| `anthropic` | PydanticAI Anthropic model/provider | Supported and forwarded | `anthropic` | Uses the Anthropic Messages API contract; an endpoint override does not make an OpenAI-compatible service compatible. |

The adapters construct SDK-backed models but do not perform a request during construction. Provider-specific feature support and model availability remain properties of the configured service.

Credentials and other sensitive connection values must be resolved from environment variables or an explicitly supplied secure configuration source. YAML `api_key` values must use a whole-value `${ENV_VAR}` placeholder; literal keys are rejected by the loader. Programmatic configuration may be supplied by a host secret manager. Example configuration must not contain real secrets. Avoid implicit process-environment access throughout agent/domain code: resolve secrets at the configuration boundary and inject the resulting provider instance configuration.

Agents must not hardcode a provider, model name, endpoint, or credential. Their PydanticAI model is constructed from the selected provider instance and the agent's model setting. Research tools, clocks, budget policies, and persistence/checkpoint components are supplied at construction or execution boundaries as appropriate. Tests can inject fake models or mocked integrations. Avoid a global service locator and a custom provider/plugin framework.

## Configuration

User-facing YAML configuration is parsed at the boundary and validated into Pydantic v2 settings/domain models by the `load_config` helper. Its `workflow` section validates finite call, loop, tool-call, result-count, token, and time budgets. Provider connection settings (integration, credentials, `base_url`, and integration-specific options) are separate from agent settings (provider instance reference and model name). Configuration loading and validation belong in the configuration layer; business decisions stay in domain services and workflow nodes. The implemented initial configuration resolves whole-value `${ENV_VAR}` placeholders at load time; the example is illustrative and not a stable public configuration contract yet.

## Persistence boundary

The package does not require a database or Redis. Workflow state is in-process unless the host supplies a LangGraph-compatible checkpointer. Checkpoint support is an optional integration boundary, not a mandatory storage implementation. Exporters should produce content representations or write only to explicitly supplied destinations; they should not choose an application's storage system.

## Extensibility and constraints

Add new agent roles as focused modules with explicit contracts and graph integration only where needed. Add tools through explicit agent dependencies. Add profiles as domain configuration and exporters as focused format adapters. Do not start with a generic plugin registry, broad inheritance hierarchy, or generic agent framework. Keep public APIs typed, asynchronous where execution can wait on I/O, observable through standard logging and workflow metadata, and independently testable.

## Important constraints

- No dependency on Django, FastAPI, Flask, or any web framework.
- No direct agent-to-agent calls; no agent-owned routing.
- No hardcoded provider, model, endpoint, credentials, or hidden global runtime state.
- Never assume an integration supports custom endpoints or OpenAI compatibility; document and enforce its actual capabilities.
- No unbounded retries, revision loops, or resource consumption.
- No required database, Redis, Docker, HTTP server, or provider-specific SDK.
