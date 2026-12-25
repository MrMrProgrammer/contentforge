"""JSON-safe typed state for checkpointable workflow execution."""

from typing import TypedDict


class ArticleWorkflowState(TypedDict, total=False):
    """JSON-compatible artifact payloads and execution metadata between nodes."""

    request: dict[str, object]
    research: dict[str, object]
    outline: dict[str, object]
    draft: dict[str, object]
    review: dict[str, object]
    quality: dict[str, object]
    article_profile: dict[str, object] | None
    status: str
    workflow_budget: dict[str, object]
    research_focus: list[str]
    agent_calls: int
    research_passes: int
    revision_passes: int
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    trace_id: str
    trace_events: list[dict[str, object]]
