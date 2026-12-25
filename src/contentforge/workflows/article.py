"""Bounded LangGraph article workflow with conditional review routing."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping, Sequence
from time import perf_counter
from typing import cast
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel
from pydantic_ai import Agent, UsageLimits

from contentforge.agents.article_team import ArticleAgents
from contentforge.agents.researcher import ResearchDependencies, ResearchSearch
from contentforge.config import WorkflowBudget
from contentforge.exceptions import WorkflowBudgetExceeded
from contentforge.quality import evaluate_article_quality
from contentforge.schemas import (
    ArticleDraft,
    ArticleOutline,
    ArticleProfile,
    ArticleQualityReport,
    ArticleRequest,
    ArticleWorkflowResult,
    PlanningInput,
    QualityFindingCategory,
    ResearchInput,
    ResearchReport,
    ReviewingInput,
    ReviewReport,
    WorkflowStatus,
    WorkflowTraceEvent,
    WritingInput,
)
from contentforge.workflows.state import ArticleWorkflowState

logger = logging.getLogger(__name__)


def build_article_workflow(
    agents: ArticleAgents,
    *,
    search: ResearchSearch,
    budget: WorkflowBudget | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    interrupt_before: Sequence[str] = (),
    profile: ArticleProfile | None = None,
) -> CompiledStateGraph:
    """Compile the bounded graph with optional checkpoint and pause support."""
    execution_budget = budget or WorkflowBudget()
    if interrupt_before and checkpointer is None:
        raise ValueError("interrupt_before requires a LangGraph checkpointer.")
    graph = StateGraph(ArticleWorkflowState)

    async def research_node(state: ArticleWorkflowState) -> dict[str, object]:
        agent_input = ResearchInput(
            request=ArticleRequest.model_validate(state["request"]),
            focus_questions=tuple(state.get("research_focus", [])),
            profile=profile,
        )
        output, event = await _run_agent(
            agents.researcher,
            node="research",
            state=state,
            budget=execution_budget,
            prompt=agent_input.model_dump_json(),
            deps=ResearchDependencies(
                search=search,
                max_results_per_search=execution_budget.max_results_per_search,
            ),
        )
        return {
            "research": cast(ResearchReport, output),
            "research_focus": [],
            "research_passes": state.get("research_passes", 0) + 1,
            **_execution_update(state, event),
        }

    async def planning_node(state: ArticleWorkflowState) -> dict[str, object]:
        agent_input = PlanningInput(
            request=ArticleRequest.model_validate(state["request"]),
            research=ResearchReport.model_validate(state["research"]),
            profile=profile,
        )
        output, event = await _run_agent(
            agents.planner,
            node="planning",
            state=state,
            budget=execution_budget,
            prompt=agent_input.model_dump_json(),
        )
        return {
            "outline": cast(ArticleOutline, output),
            **_execution_update(state, event),
        }

    async def writing_node(state: ArticleWorkflowState) -> dict[str, object]:
        agent_input = WritingInput(
            request=ArticleRequest.model_validate(state["request"]),
            outline=ArticleOutline.model_validate(state["outline"]),
            research=ResearchReport.model_validate(state["research"]),
            profile=profile,
        )
        output, event = await _run_agent(
            agents.writer,
            node="writing",
            state=state,
            budget=execution_budget,
            prompt=agent_input.model_dump_json(),
        )
        return {"draft": cast(ArticleDraft, output), **_execution_update(state, event)}

    async def revision_node(state: ArticleWorkflowState) -> dict[str, object]:
        review = ReviewReport.model_validate(state["review"])
        quality = ArticleQualityReport.model_validate(state["quality"])
        revision_notes = tuple(
            [issue.description for issue in review.issues]
            + list(review.unsupported_claims)
            + [finding.description for finding in quality.findings]
        )
        agent_input = WritingInput(
            request=ArticleRequest.model_validate(state["request"]),
            outline=ArticleOutline.model_validate(state["outline"]),
            research=ResearchReport.model_validate(state["research"]),
            profile=profile,
            revision_notes=revision_notes,
        )
        output, event = await _run_agent(
            agents.writer,
            node="revision",
            state=state,
            budget=execution_budget,
            prompt=agent_input.model_dump_json(),
        )
        return {
            "draft": cast(ArticleDraft, output),
            "revision_passes": state.get("revision_passes", 0) + 1,
            **_execution_update(state, event),
        }

    async def review_node(state: ArticleWorkflowState) -> dict[str, object]:
        agent_input = ReviewingInput(
            request=ArticleRequest.model_validate(state["request"]),
            outline=ArticleOutline.model_validate(state["outline"]),
            research=ResearchReport.model_validate(state["research"]),
            draft=ArticleDraft.model_validate(state["draft"]),
            profile=profile,
        )
        output, event = await _run_agent(
            agents.reviewer,
            node="review",
            state=state,
            budget=execution_budget,
            prompt=agent_input.model_dump_json(),
        )
        return {"review": cast(ReviewReport, output), **_execution_update(state, event)}

    def quality_node(state: ArticleWorkflowState) -> dict[str, object]:
        quality = evaluate_article_quality(
            draft=ArticleDraft.model_validate(state["draft"]),
            outline=ArticleOutline.model_validate(state["outline"]),
            research=ResearchReport.model_validate(state["research"]),
            review=ReviewReport.model_validate(state["review"]),
            profile=profile,
        )
        return {"quality": quality.model_dump(mode="json")}

    def prepare_research_node(state: ArticleWorkflowState) -> dict[str, object]:
        review = ReviewReport.model_validate(state["review"])
        report = ResearchReport.model_validate(state["research"])
        focus = [*review.unsupported_claims]
        focus.extend(issue.description for issue in review.issues)
        focus.extend(report.unresolved_questions)
        quality = ArticleQualityReport.model_validate(state["quality"])
        focus.extend(
            finding.description
            for finding in quality.findings
            if finding.category
            in {
                QualityFindingCategory.UNSUPPORTED_CLAIM,
                QualityFindingCategory.UNKNOWN_EVIDENCE_REFERENCE,
            }
        )
        return {"research_focus": list(dict.fromkeys(focus))}

    def finalize_node(state: ArticleWorkflowState) -> dict[str, object]:
        del state
        return {"status": WorkflowStatus.APPROVED.value}

    def budget_exhausted_node(state: ArticleWorkflowState) -> dict[str, object]:
        del state
        return {"status": WorkflowStatus.BUDGET_EXHAUSTED.value}

    def reserve_agent_call(state: ArticleWorkflowState) -> dict[str, object]:
        if not _can_start_agent(state, execution_budget):
            raise WorkflowBudgetExceeded(
                "The workflow agent-call or token budget is exhausted."
            )
        return {"agent_calls": state.get("agent_calls", 0) + 1}

    graph.add_node("reserve_research", reserve_agent_call)
    graph.add_node("research", research_node)
    graph.add_node("reserve_planning", reserve_agent_call)
    graph.add_node("planning", planning_node)
    graph.add_node("reserve_writing", reserve_agent_call)
    graph.add_node("writing", writing_node)
    graph.add_node("reserve_revision", reserve_agent_call)
    graph.add_node("revision", revision_node)
    graph.add_node("reserve_review", reserve_agent_call)
    graph.add_node("review", review_node)
    graph.add_node("quality", quality_node)
    graph.add_node("prepare_research", prepare_research_node)
    graph.add_node("finalize", finalize_node)
    graph.add_node("budget_exhausted", budget_exhausted_node)

    graph.add_edge(START, "reserve_research")
    graph.add_edge("reserve_research", "research")
    graph.add_edge("research", "reserve_planning")
    graph.add_edge("reserve_planning", "planning")
    graph.add_edge("planning", "reserve_writing")
    graph.add_edge("reserve_writing", "writing")
    graph.add_edge("writing", "reserve_review")
    graph.add_edge("revision", "reserve_review")
    graph.add_edge("reserve_review", "review")
    graph.add_edge("review", "quality")
    graph.add_edge("prepare_research", "reserve_research")
    graph.add_conditional_edges(
        "quality",
        lambda state: _review_route(state, execution_budget),
        {
            "approved": "finalize",
            "revise": "revision",
            "research_more": "prepare_research",
            "budget_exhausted": "budget_exhausted",
        },
    )
    graph.add_edge("finalize", END)
    graph.add_edge("budget_exhausted", END)
    return graph.compile(
        checkpointer=checkpointer,
        interrupt_before=list(interrupt_before),
    )


async def generate_article(
    request: ArticleRequest,
    *,
    agents: ArticleAgents,
    search: ResearchSearch,
    budget: WorkflowBudget | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    thread_id: str | None = None,
    trace_id: str | None = None,
    profiles: Mapping[str, ArticleProfile] | None = None,
) -> ArticleWorkflowResult:
    """Run research, planning, writing, review, and bounded review routes."""
    execution_budget = budget or WorkflowBudget()
    profile = _resolve_profile(request, profiles)
    run_config = _run_config(checkpointer, thread_id)
    graph = build_article_workflow(
        agents,
        search=search,
        budget=execution_budget,
        checkpointer=checkpointer,
        profile=profile,
    )
    run_trace_id = trace_id or str(uuid4())
    initial_state: ArticleWorkflowState = {
        "request": request.model_dump(mode="json"),
        "article_profile": profile.model_dump(mode="json") if profile else None,
        "workflow_budget": execution_budget.model_dump(mode="json"),
        "agent_calls": 0,
        "research_passes": 0,
        "revision_passes": 0,
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "total_tokens": 0,
        "trace_id": run_trace_id,
        "trace_events": [],
    }
    try:
        async with asyncio.timeout(execution_budget.workflow_timeout_seconds):
            result = await graph.ainvoke(initial_state, config=run_config)
    except Exception:
        logger.exception(
            "ContentForge workflow failed",
            extra={"contentforge_trace_id": run_trace_id},
        )
        raise
    return _result_from_state(result)


async def resume_article_workflow(
    *,
    agents: ArticleAgents,
    search: ResearchSearch,
    thread_id: str,
    checkpointer: BaseCheckpointSaver,
    budget: WorkflowBudget | None = None,
) -> ArticleWorkflowResult:
    """Resume a checkpointed run after an interruption or transient failure."""
    run_config = {"configurable": {"thread_id": thread_id}}
    checkpoint = await checkpointer.aget_tuple(run_config)
    if checkpoint is None:
        raise ValueError(f"No checkpoint exists for thread_id {thread_id!r}.")
    channel_values = checkpoint.checkpoint.get("channel_values", {})
    saved_budget_data = channel_values.get("workflow_budget")
    if budget is None and isinstance(saved_budget_data, dict):
        execution_budget = WorkflowBudget.model_validate(saved_budget_data)
    else:
        execution_budget = budget or WorkflowBudget()
        if isinstance(saved_budget_data, dict):
            saved_budget = WorkflowBudget.model_validate(saved_budget_data)
            if saved_budget != execution_budget:
                raise ValueError(
                    "Resuming requires the same workflow budget as the saved run."
                )
    saved_profile_data = channel_values.get("article_profile")
    profile = (
        ArticleProfile.model_validate(saved_profile_data)
        if isinstance(saved_profile_data, dict)
        else None
    )
    graph = build_article_workflow(
        agents,
        search=search,
        budget=execution_budget,
        checkpointer=checkpointer,
        profile=profile,
    )
    try:
        async with asyncio.timeout(execution_budget.workflow_timeout_seconds):
            result = await graph.ainvoke(None, config=run_config)
    except Exception:
        logger.exception(
            "ContentForge workflow resume failed",
            extra={"contentforge_thread_id": thread_id},
        )
        raise
    return _result_from_state(result)


def _resolve_profile(
    request: ArticleRequest,
    profiles: Mapping[str, ArticleProfile] | None,
) -> ArticleProfile | None:
    if request.profile is None:
        return None
    if profiles is None or request.profile not in profiles:
        raise ValueError(f"Unknown article profile {request.profile!r}.")
    profile = profiles[request.profile]
    if profile.name != request.profile:
        raise ValueError("The selected profile key must match its configured name.")
    return profile


def _review_route(
    state: ArticleWorkflowState,
    budget: WorkflowBudget,
) -> str:
    review = ReviewReport.model_validate(state["review"])
    quality = ArticleQualityReport.model_validate(state["quality"])
    if review.decision.value == "approved" and not quality.findings:
        return "approved"
    if not _can_start_agent(state, budget):
        return "budget_exhausted"
    requires_more_research = any(
        finding.category == QualityFindingCategory.UNKNOWN_EVIDENCE_REFERENCE
        for finding in quality.findings
    )
    if review.decision.value == "research_more" or requires_more_research:
        if state.get("research_passes", 0) < budget.max_research_passes:
            return "research_more"
        if state.get("revision_passes", 0) < budget.max_revision_passes:
            return "revise"
        return "budget_exhausted"
    if review.decision.value == "revise" or quality.findings:
        if state.get("revision_passes", 0) < budget.max_revision_passes:
            return "revise"
        return "budget_exhausted"
    return "budget_exhausted"


def _can_start_agent(state: ArticleWorkflowState, budget: WorkflowBudget) -> bool:
    if state.get("agent_calls", 0) >= budget.max_agent_calls:
        return False
    if budget.max_total_tokens is not None:
        return state.get("total_tokens", 0) < budget.max_total_tokens
    return True


def _execution_update(
    state: ArticleWorkflowState,
    event: WorkflowTraceEvent,
) -> dict[str, object]:
    return {
        "total_input_tokens": state.get("total_input_tokens", 0) + event.input_tokens,
        "total_output_tokens": state.get("total_output_tokens", 0)
        + event.output_tokens,
        "total_tokens": state.get("total_tokens", 0) + event.total_tokens,
        "trace_events": [
            *state.get("trace_events", []),
            event.model_dump(mode="json"),
        ],
    }


async def _run_agent(
    agent: Agent,
    *,
    node: str,
    state: ArticleWorkflowState,
    budget: WorkflowBudget,
    prompt: str,
    deps: object | None = None,
) -> tuple[object, WorkflowTraceEvent]:
    if state.get("agent_calls", 0) > budget.max_agent_calls or (
        budget.max_total_tokens is not None
        and state.get("total_tokens", 0) >= budget.max_total_tokens
    ):
        raise WorkflowBudgetExceeded(
            "The workflow agent-call or token budget is exhausted."
        )

    attempt = state.get("agent_calls", 0)
    start_time = perf_counter()
    remaining_tokens = (
        None
        if budget.max_total_tokens is None
        else budget.max_total_tokens - state.get("total_tokens", 0)
    )
    limits = UsageLimits(
        request_limit=budget.max_requests_per_agent,
        tool_calls_limit=budget.max_tool_calls_per_agent,
        total_tokens_limit=remaining_tokens,
    )
    try:
        async with asyncio.timeout(budget.per_agent_timeout_seconds):
            if deps is None:
                result = await agent.run(prompt, usage_limits=limits)
            else:
                result = await agent.run(prompt, deps=deps, usage_limits=limits)
    except Exception as exc:
        elapsed_ms = (perf_counter() - start_time) * 1000
        logger.exception(
            "ContentForge agent execution failed",
            extra={
                "contentforge_trace_id": state.get("trace_id", "unknown"),
                "contentforge_node": node,
                "contentforge_attempt": attempt,
                "contentforge_duration_ms": elapsed_ms,
                "contentforge_error_type": type(exc).__name__,
            },
        )
        raise

    elapsed_ms = (perf_counter() - start_time) * 1000
    usage = result.usage
    total_tokens = usage.total_tokens or 0
    input_tokens = usage.input_tokens or 0
    output_tokens = usage.output_tokens or 0
    event = WorkflowTraceEvent(
        node=node,
        attempt=attempt,
        outcome="completed",
        duration_ms=elapsed_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
    )
    logger.info(
        "ContentForge agent execution completed",
        extra={
            "contentforge_trace_id": state.get("trace_id", "unknown"),
            "contentforge_node": node,
            "contentforge_attempt": attempt,
            "contentforge_duration_ms": elapsed_ms,
            "contentforge_input_tokens": input_tokens,
            "contentforge_output_tokens": output_tokens,
            "contentforge_total_tokens": total_tokens,
        },
    )
    output = cast(BaseModel, result.output).model_dump(mode="json")
    return cast(dict[str, object], output), event


def _run_config(
    checkpointer: BaseCheckpointSaver | None,
    thread_id: str | None,
) -> dict[str, object] | None:
    if checkpointer is not None and not thread_id:
        raise ValueError(
            "thread_id is required when workflow checkpointing is enabled."
        )
    if thread_id is None:
        return None
    return {"configurable": {"thread_id": thread_id}}


def _result_from_state(state: Mapping[str, object]) -> ArticleWorkflowResult:
    return ArticleWorkflowResult.model_validate(
        {
            key: state[key]
            for key in (
                "request",
                "research",
                "outline",
                "draft",
                "review",
                "quality",
                "status",
                "trace_id",
                "trace_events",
                "agent_calls",
                "research_passes",
                "revision_passes",
                "total_input_tokens",
                "total_output_tokens",
                "total_tokens",
            )
        }
    )
