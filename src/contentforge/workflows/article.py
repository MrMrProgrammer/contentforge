"""Minimal LangGraph article workflow wiring; no generation logic yet."""

from typing import cast

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from contentforge.schemas import ArticleRequest, WorkflowReceipt
from contentforge.workflows.state import ArticleWorkflowState


def _prepare_request(state: ArticleWorkflowState) -> ArticleWorkflowState:
    """Validate the request boundary and mark it ready for later workflow nodes."""
    request = ArticleRequest.model_validate(state["request"])
    return {"receipt": WorkflowReceipt(status="prepared", request=request)}


def build_article_workflow() -> CompiledStateGraph:
    """Compile a deterministic single-node LangGraph workflow skeleton."""
    graph = StateGraph(ArticleWorkflowState)
    graph.add_node("prepare_request", _prepare_request)
    graph.add_edge(START, "prepare_request")
    graph.add_edge("prepare_request", END)
    return graph.compile()


async def prepare_article_request(request: ArticleRequest) -> WorkflowReceipt:
    """Run the graph skeleton and return its preparation receipt.

    This function validates workflow wiring only. It does not call an LLM or
    claim that an article has been researched, written, or reviewed.
    """
    graph = build_article_workflow()
    result = await graph.ainvoke({"request": request})
    return cast(WorkflowReceipt, result["receipt"])
