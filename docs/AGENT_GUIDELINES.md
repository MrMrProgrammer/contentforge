# Agent Guidelines

These rules apply to every PydanticAI agent added to ContentForge.

## Contract and responsibility

- Give each agent one clear article-domain responsibility.
- Define explicit Pydantic input and output schemas. Outputs must be structured and validated; do not use untyped prose as an inter-agent contract.
- Keep prompts/instructions focused on the role and its contract. Represent evidence, uncertainty, and limitations in the relevant output schema.
- Agents must not call other agents and must not own workflow routing. LangGraph nodes and conditional edges coordinate the work.
- Do not let an agent read unrelated workflow state. Pass only the request, prior outputs, and dependencies it needs.

## Runtime, tools, and budgets

- Use PydanticAI's native `Agent` abstraction; do not create a custom `BaseAgent` without a demonstrated requirement.
- Supply tools and dependencies explicitly. Do not silently discover tools from global state.
- Receive model configuration through the supported runtime/configuration boundary. Never hardcode provider credentials, endpoint URLs, or model names. YAML credentials must use environment placeholders or be injected through a host secure configuration source.
- Select a named provider instance through agent configuration; keep the instance's connection settings separate from the agent's model name.
- Do not assume the selected integration supports custom Base URLs or OpenAI-compatible APIs. Respect its documented capabilities; the configured instance `base_url` must reach the underlying SDK whenever that integration supports it. If endpoint overrides are unsupported, fail configuration validation clearly instead of silently ignoring the URL.
- Keep provider integrations SDK-backed and separately installable. Document the provider API contract, endpoint override behavior, SDK extra, and compatibility gaps; never infer protocol compatibility from the presence of a `base_url`.
- Respect per-call and whole-workflow budgets, including timeouts and finite attempt limits. Tool/network budgets must be explicit where applicable.
- Follow the selected article profile and preserve its audience, tone, style, topic, length, and SEO requirements where the agent role applies. Writers should return SEO metadata when the selected profile requests it.
- Attach only evidence identifiers present in the supplied research. The deterministic quality gate checks references and coverage but cannot validate whether cited sources are true or independent.
- Make failures and retries observable with appropriate exceptions, structured results, and standard logging/trace metadata. Never silently convert a failure into success-shaped content.

## Adding an agent

1. State the single responsibility and the data it needs.
2. Add or refine Pydantic input/output contracts in the relevant schema module.
3. Implement a focused agent module around the native PydanticAI abstraction, with injected model, dependencies, and tools.
4. Add isolated tests using a fake or mocked provider, including invalid output and failure cases.
5. Integrate the agent at a LangGraph node and document only the state transitions it requires.
6. Update architecture/workflow docs and public API exports if the contract is public.

Do not modify unrelated agents, introduce a generic registry, or make agents coordinate by importing one another. Keep each change small and testable.
