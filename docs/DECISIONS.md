# Architecture Decisions

These initial decisions describe the intended package architecture. They can be revised through a documented change when implementation evidence warrants it.

## ADR-001: ContentForge is an independent Python package

**Status:** Accepted

**Context:** Article generation should be usable from scripts, services, notebooks, and different host applications. A framework-owned application would limit reuse and impose unrelated runtime requirements.

**Decision:** Build ContentForge as a distributable Python library with a framework-neutral public API.

**Consequences:** Consumers control process lifecycle and application integration. Public APIs need stable contracts and clear configuration. HTTP endpoints and UI integrations live outside this package.

**Alternatives considered:** A FastAPI/Django application; a private application module. Both couple the project to one deployment shape and reduce reuse.

## ADR-002: PydanticAI executes specialized agents

**Status:** Accepted

**Context:** The project needs role-focused LLM agents, explicit tools/dependencies, provider support, and structured result validation.

**Decision:** Use PydanticAI's native Agent abstraction for agent execution and provider communication. Declare the slim core distribution so provider-specific SDK extras are not all installed by default.

**Consequences:** Agent implementations follow PydanticAI APIs and configuration. Provider choices remain explicit at runtime, and provider SDKs can be installed selectively by consumers. ContentForge does not build a parallel agent base class or duplicate provider protocol handling.

**Alternatives considered:** Direct provider SDK calls in every agent, which tightly couple domain code to providers; another agent framework, which would conflict with the selected stack.

## ADR-003: LangGraph orchestrates workflows

**Status:** Accepted

**Context:** Article generation has shared state, conditional review decisions, bounded retries/revisions, and a future need for checkpoint/resume.

**Decision:** Use LangGraph StateGraph and related APIs to define and execute workflow nodes and transitions. Do not add a separate LLM orchestrator agent.

**Consequences:** Routing and loop limits are explicit graph/application logic. Graph state and node updates must be documented and testable. Checkpointing can be integrated without making a database mandatory.

**Alternatives considered:** Directly calling agents in a handwritten chain, which becomes harder to inspect as routing grows; a separate LLM orchestrator, which adds nondeterminism to workflow control.

## ADR-004: Pydantic v2 defines structured contracts

**Status:** Accepted

**Context:** Requests, agent handoffs, article artifacts, and configuration need predictable validation and schema generation.

**Decision:** Use Pydantic v2 models for domain and configuration contracts, including the structured outputs supplied to PydanticAI.

**Consequences:** Schema changes are explicit and can be validated independently. Domain models should represent evidence and review outcomes rather than relying on free-form strings for control flow.

**Alternatives considered:** Unvalidated dictionaries, which defer errors to runtime; custom validation code, which duplicates an established library.

## ADR-005: Public execution is async-first

**Status:** Accepted

**Context:** Model calls and research tools are I/O-bound and often asynchronous. A reusable library should fit async host applications and avoid blocking the event loop.

**Decision:** Design public orchestration and agent execution APIs for asynchronous use. Keep pure, inexpensive helpers synchronous where appropriate.

**Consequences:** Tests must cover async execution. Synchronous applications may call the library from their own async boundary or provide their own integration; ContentForge should not create hidden event loops.

**Alternatives considered:** Sync-only APIs, which complicate integration with async providers; dual APIs from day one, which duplicate surface area before a concrete need.

## ADR-006: Persistence and HTTP APIs are outside the package

**Status:** Accepted

**Context:** Requiring a database, Redis, or web server would add deployment assumptions to a library whose central concern is article generation.

**Decision:** Keep persistence and HTTP APIs out of core. Accept optional, explicit integrations such as LangGraph checkpointers when needed; leave API and storage selection to host applications.

**Consequences:** The default package can run without infrastructure. Persistence contracts and checkpoint support need integration tests when introduced, and storage credentials remain host-managed.

**Alternatives considered:** Bundled database/storage service or web API, which increases dependencies and reduces portability; a mandatory persistence abstraction before a use case exists, which is premature.

## ADR-007: Start with article generation, not a generic agent framework

**Status:** Accepted

**Context:** The portfolio goal is to demonstrate practical agentic engineering through a concrete, testable domain. Generic registries and broad abstractions can obscure the article workflow before it is understood.

**Decision:** Implement the four article roles and their domain contracts first. Generalize only when repeated, concrete requirements justify it.

**Consequences:** Initial abstractions will be article-specific and easier to validate end to end. New domains may require later design work rather than being promised by the first release.

**Alternatives considered:** A generic agent platform, which increases scope and encourages speculative abstractions; a single monolithic agent, which loses role separation and targeted review/revision.

## ADR-008: Defer the license choice

**Status:** Undecided

**Context:** A license grants permissions and imposes terms; none was selected in the project request. Choosing one on behalf of maintainers would invent a policy.

**Decision:** Do not create a `LICENSE` file or advertise an open-source license until the owner selects one. Package metadata does not declare a license or license classifier.

**Consequences:** Redistribution rights remain unspecified and the repository is not presented as open source. Before publishing, the owner should choose and add an appropriate license and update package metadata/classifiers.

**Alternatives considered:** MIT, Apache-2.0, and other licenses; each requires an owner decision about permissions and conditions.


## ADR-009: Provider endpoints belong to named provider instances

**Status:** Accepted

**Context:** LLM traffic may go to official provider endpoints, OpenAI-compatible gateways, proxies, aggregators, or self-hosted inference services. The same SDK/API integration may be used with different credentials and URLs, and different agents may choose different models. Assuming the SDK's official default endpoint would prevent these deployments.

**Decision:** Separate provider integration from provider instance and agent configuration. An integration identifies the SDK/API compatibility. A named provider instance configures that integration with credentials and connection settings, including an optional per-instance `base_url`. Agent configuration selects the provider instance and supplies its model name. Use the SDK default when `base_url` is omitted and supported; pass an explicit custom URL through the integration to the SDK when supported. Resolve credentials from environment variables or secure configuration sources. Document custom URL, protocol compatibility, and capability limits for each integration.

**Consequences:** Multiple provider instances can share one integration while using different endpoints and credentials. Model names remain independently configurable per agent. An endpoint override does not promise that a remote API supports every feature or is fully OpenAI-compatible. Provider SDKs remain optional where practical; ContentForge should use SDK endpoint support rather than add a custom HTTP client or duplicate provider abstraction. Integrations without endpoint override support must state that limitation, and configuration that supplies an unsupported `base_url` must fail clearly rather than silently ignoring it.

**Alternatives considered:** Assuming official SDK endpoints, which excludes gateways and self-hosted services; one provider configuration per agent, which duplicates connection settings and obscures shared instances; a ContentForge-owned HTTP client, which duplicates SDK functionality and provider behavior.

## ADR-010: Quality checks are a deterministic gate after review

**Status:** Accepted

**Context:** Model review can identify unsupported claims and editorial problems, but structured contracts also allow repeatable checks for evidence identifiers, outline coverage, profile requirements, and requested SEO metadata. These checks should influence bounded workflow routing without suggesting that machine validation proves source accuracy.

**Decision:** Run a deterministic quality evaluator after each Reviewer call. It validates draft evidence references against the research report, section evidence linkage, outline heading coverage, profile required/excluded topics and target length, and requested SEO fields and keyword presence. The evaluator surfaces Reviewer-reported unsupported claims. Any finding prevents approval and routes to bounded revision or, for unknown evidence identifiers, focused research. Reports explicitly represent only these checks and do not claim to prove truth, independence, or accurate interpretation of sources.

**Consequences:** Quality rules are testable without an LLM or network. A selected profile is passed as domain configuration to relevant agents and persisted in workflow state so checkpoint resume keeps the same requirements. Search stays an injected capability; the optional Tavily adapter is an SDK-backed implementation. Host applications can supply other search implementations.

**Alternatives considered:** Trusting only the Reviewer decision, which leaves detectable contract problems unguarded; adding a second LLM fact-checker, which adds cost and nondeterminism without establishing truth; implementing a ContentForge HTTP search client, which duplicates service SDK functionality.

## ADR-011: Provider SDK adapters remain optional and explicit

**Status:** Accepted

**Context:** Production deployments need more than one provider API, while the core library should avoid forcing every SDK dependency on every consumer. Endpoint overrides and API compatibility also differ by provider.

**Decision:** Provide explicit PydanticAI-backed OpenAI and Anthropic integrations as separate optional extras. Hosts pass integration instances into agent construction. Each adapter advertises custom `base_url` support and forwards the configured endpoint to its SDK provider. OpenAI-compatible behavior is not inferred for Anthropic or any other provider API.

**Consequences:** Consumers install only the SDK extras they use. Fake integrations remain the default path for CI and deterministic workflow tests. Adding a provider requires a documented API/protocol contract, SDK extra, endpoint capability, and constructor tests.

**Alternatives considered:** Installing every provider SDK as a core dependency; routing every integration through a custom HTTP client; assuming all providers expose an OpenAI-compatible API.

## ADR-012: Cost rates are supplied by evaluation operators

**Status:** Accepted

**Context:** Provider pricing and cache/tool billing change over time, and some gateway or self-hosted endpoints use private rate cards. Embedding rates in a versioned library would create stale or misleading cost claims.

**Decision:** Expose input and output token counts with workflow traces and document a cost estimation formula that uses a dated external rate card. ContentForge does not fetch prices or claim estimated costs are invoices.

**Consequences:** Evaluations can compare model usage and estimate cost with transparent assumptions. Exact billing, cache rates, retries, and separate tool charges require provider-side records.

**Alternatives considered:** Bundling a price catalog, which would become stale and would not cover private endpoints; omitting token detail, which would make cost evaluation harder; making network pricing lookups a runtime requirement.
