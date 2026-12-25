# Article Workflow

## Graph shape

LangGraph owns workflow execution and routing. Each agent node calls its PydanticAI agent and agents do not invoke one another. Pydantic models define agent inputs and outputs. The graph is fixed through the first review and then routes according to the validated `ReviewReport.decision`.

```mermaid
flowchart TD
    Start([Start]) --> Research[Researcher]
    Research --> Plan[Planner]
    Plan --> Write[Writer]
    Write --> Review[Reviewer]
    Review --> Quality[Evidence, profile, and SEO checks]
    Quality -->|approved and checks pass| Finalize[Return approved result]
    Quality -->|revision required and budget remains| Revision[Targeted Writer revision]
    Revision --> Review
    Quality -->|research needed and budget remains| Focus[Prepare open questions]
    Focus --> Research
    Quality -->|loop or call budget exhausted| Limited[Return bounded outcome]
    Finalize --> End([End])
    Limited --> End
```

The revision path carries the review issues and unsupported claims to the Writer. The research-more path focuses the next Researcher call on unresolved questions, unsupported claims, and review issues. Exhaustion returns the latest artifacts with `WorkflowStatus.BUDGET_EXHAUSTED`; it never marks a draft approved.

## Nodes and responsibilities

- **Research:** call the Researcher with the request, optional profile, and focus questions. Search is an explicitly injected async capability. Return a validated `ResearchReport` with sources, evidence, uncertainty, and limitations.
- **Planning:** call the Planner with the request, current research report, and optional profile. Return an audience-aware `ArticleOutline` that refers to evidence identifiers.
- **Writing:** call the Writer with request, outline, research, and optional profile. Return an `ArticleDraft` with evidence identifiers on sections and SEO metadata when requested.
- **Revision:** call the same Writer role with the current outline and evidence plus concrete review issues and unsupported claims. This is a separate graph node, not an agent-to-agent call.
- **Review:** call the Reviewer with request, outline, research, and draft. Return support/completeness/clarity scores, issues, unsupported claims, and `approved`, `revise`, or `research_more`.
- **Quality:** check evidence references and coverage, outline completion, and selected profile topic, length, and SEO requirements. This deterministic gate cannot establish source truth or independence.
- **Finalize:** set the workflow status to approved and return the artifacts.
- **Budget exhausted:** return the current artifacts and latest review with a non-approved terminal status.

## State and transitions

State includes the request, selected profile, latest research report, outline, draft, review, quality report, focus questions, agent-call/research/revision counters, total reported tokens, trace identifier, and trace events. Schema instances are encoded as JSON-compatible dictionaries in graph state and revalidated when a node consumes them. This keeps checkpoints portable and avoids serializing live Pydantic objects.

Each agent invocation passes through a reservation node first. The reservation counts the call before model execution, so a failed node that resumes from a checkpoint still consumes its budget. The main path is Research → Planning → Writing → Review → Quality. The combined review and quality result routes as follows:

- `approved` routes to finalization only when quality findings are empty.
- `revise` routes to targeted revision and then Review if revision and total-call budgets remain.
- `research_more` routes to focused research and then Planning, Writing, and Review if research and total-call budgets remain.
- A requested loop that has reached its limit routes to the bounded outcome.
- Unknown evidence identifiers request focused additional research when budget remains; other quality findings request revision.

Routing is deterministic application logic. No separate LLM orchestrator decides graph transitions.

## Budgets and limits

`WorkflowBudget` is Pydantic-validated and can be set in YAML under `workflow` or passed directly to `generate_article`. Initial defaults are two research passes, two revision passes, sixteen agent calls, four model requests per agent invocation, five tool calls per agent invocation, ten returned results per search call, a 120-second per-agent timeout, and a 600-second workflow-run timeout. `max_total_tokens` is optional and, when set, is passed as a remaining PydanticAI usage limit across calls. Limits must remain finite; invalid values are rejected during configuration validation.

A full first pass needs four agent calls, so `max_agent_calls` cannot be configured below four. A review decision that asks for another call after the call or token budget is exhausted ends with `budget_exhausted`. PydanticAI enforces per-invocation request, tool-call, and token limits; the injected search result count is capped; asyncio timeouts bound agent and full-run duration. A resumed invocation has a fresh wall-clock timeout, while saved call, loop, and token counters remain in checkpoint state.

## Checkpoints and resumption

Checkpointing is optional and supplied as a LangGraph `BaseCheckpointSaver`. When checkpointing is enabled, callers supply a stable `thread_id`. `build_article_workflow` can use LangGraph's `interrupt_before` for an application-controlled pause. `resume_article_workflow` continues that checkpoint under the same thread ID. The run stores its budget in checkpoint state; resumption reuses it and rejects a conflicting budget. The default package still works without any persistence service.

## Failure handling and observability

Provider, tool, output-validation, usage-limit, and timeout failures propagate to the caller. Agent failures are logged with trace ID, node, global attempt number, elapsed time, and exception type; prompts, credentials, and source payloads are not logged. Completed calls produce `WorkflowTraceEvent` entries with node, attempt, outcome, duration, input tokens, output tokens, and total reported token count. The returned result includes these events and aggregate token counters; cost rates are supplied externally because provider pricing changes over time.

Transient failures are not automatically retried in this phase. A caller can resume a checkpointed failed run; retry classification and automatic recovery remain future work. Review-driven research and revision loops are always bounded by `WorkflowBudget`.

## Human review

The Reviewer recommendation is currently model output and workflow routing follows it automatically when budgets permit. An application can pause a graph with LangGraph's checkpoint/interrupt support. A structured human feedback schema and human approval policy are future additions; a model recommendation does not represent human approval.
