# Article Workflow

## Graph shape

LangGraph owns workflow execution. Each agent node invokes its PydanticAI agent and agents do not invoke one another. Pydantic schemas define each node's input/output boundary. The current graph executes the fixed Research → Planning → Writing → Review path.

```mermaid
flowchart TD
    Start([Start]) --> Research[Researcher node]
    Research --> Plan[Planner node]
    Plan --> Write[Writer node]
    Write --> Review[Reviewer node]
    Review -->|approved| Finalize[Finalize article]
    Review -->|revise and budget remains| Revise[Writer revision node]
    Revise --> Review
    Review -->|research_more and budget remains| ResearchAgain[Research node with open questions]
    ResearchAgain --> Plan
    Review -->|limit reached| Limited[Return bounded outcome]
    Finalize --> End([End])
    Limited --> End
```

The straight-through path is implemented. The review decision branches in the diagram are planned for Phase 3; in Phase 2 the graph returns the review report without routing, retrying, or revising.

## Nodes and responsibilities

- **Research:** gather relevant sources and evidence through explicitly supplied tools; identify gaps. Return a structured `ResearchReport`.
- **Planning:** combine the request and research report into a structured `ArticleOutline` with audience, objective, and section intent.
- **Writing:** produce an `ArticleDraft` grounded in the outline and evidence. A revision call receives the review findings and revises targeted content.
- **Review:** evaluate factual support, completeness, clarity, and writing quality. Return a `ReviewReport` and one of `approved`, `revise`, or `research_more`.
- **Workflow result (Phase 2):** return the request, research report, outline, draft, and review report. A `revise` or `research_more` decision remains a recommendation and does not cause a loop yet. A finalization node that only exposes an approved draft is planned with Phase 3 routing.

## State and transitions

Current workflow state contains the request, research report, outline, draft, and review. Future state should add research/revision counters, budget usage/remaining limits, and trace/run identifiers as Phase 3 capabilities are implemented. Keep updates explicit and serializable when checkpointing is enabled. Nodes receive only the fields they require.

The fixed forward path is Research → Planning → Writing → Review. Review determines the next edge:

- `approved` routes to finalization.
- `revise` routes to targeted writing revision and then back to review.
- `research_more` routes to another research pass, then planning, writing, and review.

Routing is deterministic application logic based on the validated review decision and state budgets. No separate LLM orchestrator decides graph transitions.

## Retry, revision, and limits

Research retries should focus on unresolved questions when possible. Revision should apply specific review findings rather than restart the entire workflow by default. Configure maximum research passes, revision passes, total agent calls, and any relevant time/token/tool budgets. Exact defaults are Phase 3 implementation decisions and must be conservative and documented. All loops must terminate when a limit is reached.

If a requested loop cannot continue because its limit is exhausted, return a visible bounded outcome with the latest artifacts and review, or raise a documented workflow exception if no valid result can be returned. Do not silently mark an unapproved draft as approved.

## Failure handling and observability

Distinguish provider/tool failures, schema validation failures, exhausted budgets, and review outcomes. Retry only explicitly classified transient failures and only within limits. Log workflow/run identifiers, node, attempt, duration, and outcome; avoid logging credentials or sensitive prompt payloads by default. Preserve enough context to diagnose failures.

## Human review and checkpointing

Checkpointing is optional and supplied at the integration boundary. Future human-in-the-loop support can pause a run before finalization or after a review decision, accept structured feedback, and resume through LangGraph state. Human intervention must be explicit in state and trace data; it is not part of the initial foundation implementation.
