# Roadmap

Phases are sequential: each phase depends on acceptance of the preceding phase. There are no calendar deadlines. Scope and acceptance criteria may be refined as implementation exposes concrete needs.

## Phase 0 — Project Foundation

**Status:** Completed as the foundation baseline.

**Objectives:** Establish package metadata, project documentation, engineering rules, and the smallest useful test setup.

**Deliverables:** `pyproject.toml`; package initializer; docs for architecture, development, agents, workflow, decisions, and roadmap; baseline package smoke test.

**Acceptance criteria:** Package metadata parses and builds; development tools are configured; package imports; the foundation test passes; documentation accurately described the foundation-only scope at the end of Phase 0.

**Dependencies:** None.

## Phase 1 — Core Integration

**Status:** Implemented as the current core integration scaffold.

**Objectives:** Establish safe contracts and a runnable technical path through the selected frameworks.

**Deliverables:** Pydantic request and result schemas; validated YAML configuration with separate provider integrations, named provider instances, and agent model settings; PydanticAI model/agent setup with explicit injection; per-instance `base_url` forwarding through SDK-supported integrations; LangGraph state and minimal workflow wiring; fake/mock model strategy; first executable workflow skeleton.

**Acceptance criteria:** A deterministic test executes the graph without credentials or network access; invalid config and structured data fail clearly; framework responsibilities remain separated; runtime configuration has no hardcoded model name; custom endpoint values are preserved for integrations that support them; unsupported endpoint/protocol capabilities are rejected or documented; tests cover default endpoint behavior and custom URL forwarding without live credentials; YAML rejects literal API keys and reports missing environment variables clearly. The initial implementation satisfies these criteria for its OpenAI integration and fake integration boundary.

**Dependencies:** Phase 0.

## Phase 2 — Article Generation

**Status:** Implemented; its four agents and contracts form the current workflow path.

**Objectives:** Deliver the first useful end-to-end article flow.

**Deliverables:** Researcher, Planner, Writer, and Reviewer agents; validated research, outline, draft, and review contracts; English and Persian content handling; initial article outputs.

**Acceptance criteria:** An injected fake provider exercises the complete flow; outputs satisfy schemas; each agent has one documented responsibility; English and Persian language instructions are included; evidence references and unsupported claims are represented explicitly. The initial implementation satisfies these criteria; review routing and bounded loops were implemented in Phase 3.

**Dependencies:** Phase 1.

## Phase 3 — Agentic Capabilities

**Status:** Implemented with bounded review routes, optional checkpointing, and execution tracing.

**Objectives:** Make workflow decisions bounded, resumable, and inspectable.

**Deliverables:** Conditional review routing; bounded research-more and targeted revision loops; configurable call, token, tool, search-result, and time budgets; optional LangGraph checkpointing and resume; workflow/agent tracing.

**Acceptance criteria:** Approval, revision, research-more, exhaustion, and failure paths have deterministic tests; loops stop at configured limits; checkpointing remains optional and a paused run resumes with the saved budget; traces expose node and attempt outcomes without leaking secrets. The current implementation satisfies these criteria for fake models and an in-memory checkpointer.

**Dependencies:** Phase 2.

## Phase 4 — Content Quality

**Status:** Implemented with deterministic evidence, profile, and SEO checks and optional Tavily search support.

**Objectives:** Improve evidence quality and adapt article outputs to intended publication needs.

**Deliverables:** Stronger fact-checking and quality evaluation; SEO metadata/capabilities; article profiles; optional search tool integrations.

**Acceptance criteria:** Quality criteria are documented and testable; external search is injected and optional; profile and SEO changes preserve core article contracts; evaluations identify limitations and evidence provenance. Implemented checks validate evidence references, outline coverage, profile topics and target length, and requested SEO fields; they do not prove source truth or independence.

**Dependencies:** Phase 3.

## Phase 5 — Production Readiness

**Status:** In progress. OpenAI and Anthropic SDK adapters, multi-version CI, runnable examples, evaluation guidance, and a release checklist are implemented. A release remains blocked on the owner's license decision; no live provider calls or publication have been performed.

**Objectives:** Prepare a stable, documented library release.

**Deliverables:** Additional provider coverage; complete examples and user documentation; integration tests; performance and cost evaluation; packaging metadata and PyPI release process.

**Acceptance criteria:** Supported provider paths and compatibility are documented; integration checks can run with controlled credentials or fakes; package artifacts install cleanly; release process includes versioning, changelog, and compatibility review. CI covers Python 3.11–3.14 and all optional SDK extras, and produces validated wheel and source distributions. Release publication still requires a license decision and maintainer-controlled PyPI authorization.

**Dependencies:** Phase 4.
