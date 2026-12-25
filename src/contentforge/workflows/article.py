"""Linear LangGraph article workflow: research, plan, write, and review."""

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from contentforge.agents.article_team import ArticleAgents
from contentforge.agents.researcher import ResearchDependencies, ResearchSearch
from contentforge.schemas import (
    ArticleRequest,
    ArticleWorkflowResult,
    PlanningInput,
    ResearchInput,
    ReviewingInput,
    WritingInput,
)
from contentforge.workflows.state import ArticleWorkflowState


def build_article_workflow(
    agents: ArticleAgents,
    *,
    search: ResearchSearch,
) -> CompiledStateGraph:
    """Compile the fixed four-node article workflow.

    The Reviewer decision is returned as data. Conditional routing and revision
    loops are intentionally deferred to Phase 3.
    """
    graph = StateGraph(ArticleWorkflowState)

    async def research_node(state: ArticleWorkflowState) -> ArticleWorkflowState:
        agent_input = ResearchInput(request=state["request"])
        result = await agents.researcher.run(
            agent_input.model_dump_json(),
            deps=ResearchDependencies(search=search),
        )
        return {"research": result.output}

    async def planning_node(state: ArticleWorkflowState) -> ArticleWorkflowState:
        agent_input = PlanningInput(
            request=state["request"],
            research=state["research"],
        )
        result = await agents.planner.run(agent_input.model_dump_json())
        return {"outline": result.output}

    async def writing_node(state: ArticleWorkflowState) -> ArticleWorkflowState:
        agent_input = WritingInput(
            request=state["request"],
            outline=state["outline"],
            research=state["research"],
        )
        result = await agents.writer.run(agent_input.model_dump_json())
        return {"draft": result.output}

    async def review_node(state: ArticleWorkflowState) -> ArticleWorkflowState:
        agent_input = ReviewingInput(
            request=state["request"],
            outline=state["outline"],
            research=state["research"],
            draft=state["draft"],
        )
        result = await agents.reviewer.run(agent_input.model_dump_json())
        return {"review": result.output}

    graph.add_node("research", research_node)
    graph.add_node("planning", planning_node)
    graph.add_node("writing", writing_node)
    graph.add_node("review", review_node)
    graph.add_edge(START, "research")
    graph.add_edge("research", "planning")
    graph.add_edge("planning", "writing")
    graph.add_edge("writing", "review")
    graph.add_edge("review", END)
    return graph.compile()


async def generate_article(
    request: ArticleRequest,
    *,
    agents: ArticleAgents,
    search: ResearchSearch,
) -> ArticleWorkflowResult:
    """Run one research-to-review pass and return all structured artifacts."""
    graph = build_article_workflow(agents, search=search)
    result = await graph.ainvoke({"request": request})
    return ArticleWorkflowResult.model_validate(
        {
            "request": request,
            "research": result["research"],
            "outline": result["outline"],
            "draft": result["draft"],
            "review": result["review"],
        }
    )
