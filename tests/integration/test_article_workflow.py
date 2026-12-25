"""End-to-end article workflow test with PydanticAI's deterministic fake model."""

from copy import deepcopy

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from pydantic_ai.models import Model
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.test import TestModel

from contentforge.agents import build_article_agents
from contentforge.config import (
    ContentForgeConfig,
    ProviderInstanceConfig,
    WorkflowBudget,
)
from contentforge.integrations import ProviderIntegration
from contentforge.schemas import (
    ArticleProfile,
    ArticleRequest,
    ResearchSource,
    SEORequirements,
    WorkflowStatus,
)
from contentforge.workflows import (
    build_article_workflow,
    generate_article,
    resume_article_workflow,
)

OUTPUTS = {
    "researcher-model": {
        "topic": "باغ‌های شهری",
        "language": "fa",
        "sources": [
            {
                "id": "source-1",
                "title": "Urban gardens report",
                "url": "https://example.test/gardens",
                "publisher": "Example Institute",
            }
        ],
        "findings": [
            {
                "id": "finding-1",
                "statement": "Gardens can support urban biodiversity.",
                "source_ids": ["source-1"],
                "evidence": "The report describes habitat and pollinator benefits.",
                "confidence": 0.9,
            }
        ],
        "unresolved_questions": [],
        "limitations": [],
    },
    "planner-model": {
        "title": "باغ‌های شهری و تنوع زیستی",
        "audience": "خوانندگان عمومی",
        "objective": "توضیح نقش باغ‌های شهری در تنوع زیستی",
        "language": "fa",
        "sections": [
            {
                "heading": "زیستگاه‌های کوچک",
                "purpose": "توضیح نقش زیستگاهی",
                "key_points": ["فضاهای سبز پیوسته"],
                "evidence_ids": ["finding-1"],
            }
        ],
    },
    "writer-model": {
        "title": "باغ‌های شهری و تنوع زیستی",
        "language": "fa",
        "introduction": "باغ‌های شهری می‌توانند به طبیعت محلی کمک کنند.",
        "sections": [
            {
                "heading": "زیستگاه‌های کوچک",
                "content": "این باغ‌ها منابعی برای گونه‌های شهری فراهم می‌کنند.",
                "evidence_ids": ["finding-1"],
            }
        ],
        "conclusion": "طراحی سنجیده می‌تواند این فواید را تقویت کند.",
    },
    "review-model": {
        "decision": "approved",
        "summary": "The draft is supported and complete.",
        "issues": [],
        "unsupported_claims": [],
        "factual_support_score": 0.9,
        "completeness_score": 0.9,
        "clarity_score": 0.9,
    },
}

ENGLISH_OUTPUTS = deepcopy(OUTPUTS)
ENGLISH_OUTPUTS["researcher-model"].update(
    topic="Urban gardens",
    language="en",
)
ENGLISH_OUTPUTS["researcher-model"]["findings"][0].update(
    statement="Gardens can support urban biodiversity.",
    evidence="The report describes habitat and pollinator benefits.",
)
ENGLISH_OUTPUTS["planner-model"].update(
    title="Urban gardens and biodiversity",
    audience="General readers",
    objective="Explain the role of urban gardens in biodiversity",
    language="en",
)
ENGLISH_OUTPUTS["writer-model"].update(
    title="Urban gardens and biodiversity",
    language="en",
    introduction="Urban gardens can support local nature.",
    conclusion="Thoughtful design can strengthen these benefits.",
)
ENGLISH_OUTPUTS["writer-model"]["sections"][0].update(
    heading="Small habitats",
    content="These gardens can provide resources for urban species.",
)
ENGLISH_OUTPUTS["planner-model"]["sections"][0].update(
    heading="Small habitats",
    purpose="Explain habitat value",
    key_points=["Connected green spaces"],
)


class FakeIntegration:
    """Return a deterministic PydanticAI TestModel for each configured role."""

    def __init__(self, outputs: dict[str, dict[str, object]]) -> None:
        self.outputs = outputs

    name = "fake"
    supports_custom_base_url = True

    def create_model(
        self,
        *,
        provider: ProviderInstanceConfig,
        model_name: str,
    ) -> Model:
        del provider
        return TestModel(
            model_name=model_name,
            custom_output_args=self.outputs[model_name],
        )


class FailingResearchIntegration(FakeIntegration):
    """Fake model integration that fails its Researcher call on demand."""

    def create_model(
        self,
        *,
        provider: ProviderInstanceConfig,
        model_name: str,
    ) -> Model:
        del provider
        if model_name == "researcher-model":

            def fail(messages, info):
                del messages, info
                raise RuntimeError("deterministic fake provider failure")

            return FunctionModel(fail, model_name=model_name)
        return super().create_model(
            provider=ProviderInstanceConfig(integration="fake"),
            model_name=model_name,
        )


class FakeSearch:
    """Return one known source so the researcher tool path is deterministic."""

    def __init__(self) -> None:
        self.limits: list[int] = []

    async def search(self, query: str, *, limit: int) -> list[ResearchSource]:
        del query
        self.limits.append(limit)
        return [
            ResearchSource(
                id="source-1",
                title="Urban gardens report",
                url="https://example.test/gardens",
                publisher="Example Institute",
            )
        ]


def _article_agents(
    outputs: dict[str, dict[str, object]], *, fail_research: bool = False
):
    config = ContentForgeConfig(
        providers={"test": ProviderInstanceConfig(integration="fake")},
        agents={
            name: {"provider": "test", "model": model_name}
            for name, model_name in {
                "researcher": "researcher-model",
                "planner": "planner-model",
                "writer": "writer-model",
                "reviewer": "review-model",
            }.items()
        },
    )
    integration: ProviderIntegration = FakeIntegration(outputs)
    if fail_research:
        integration = FailingResearchIntegration(outputs)
    agents = build_article_agents(config, integrations={"fake": integration})
    return agents, FakeSearch()


@pytest.mark.parametrize(
    ("language", "topic", "outputs"),
    [("fa", "باغ‌های شهری", OUTPUTS), ("en", "Urban gardens", ENGLISH_OUTPUTS)],
)
@pytest.mark.asyncio
async def test_full_workflow_runs_with_fake_models(language, topic, outputs) -> None:
    agents, search = _article_agents(outputs)

    result = await generate_article(
        ArticleRequest(topic=topic, language=language),
        agents=agents,
        search=search,
        budget=WorkflowBudget(max_results_per_search=2),
        trace_id="language-test",
    )

    assert result.research.language == language
    assert result.outline.language == language
    assert result.draft.language == language
    assert result.review.decision.value == "approved"
    assert result.status == WorkflowStatus.APPROVED
    assert result.research.findings[0].source_ids == ("source-1",)
    assert result.agent_calls == 4
    assert result.total_input_tokens == sum(
        event.input_tokens for event in result.trace_events
    )
    assert result.total_output_tokens == sum(
        event.output_tokens for event in result.trace_events
    )
    assert [event.node for event in result.trace_events] == [
        "research",
        "planning",
        "writing",
        "review",
    ]
    assert result.trace_id == "language-test"
    assert search.limits and all(limit <= 2 for limit in search.limits)


@pytest.mark.asyncio
async def test_revision_route_is_targeted_and_stops_at_revision_limit() -> None:
    outputs = deepcopy(OUTPUTS)
    outputs["review-model"]["decision"] = "revise"
    outputs["review-model"]["unsupported_claims"] = ["Clarify the habitat claim."]
    agents, search = _article_agents(outputs)

    result = await generate_article(
        ArticleRequest(topic="Urban gardens"),
        agents=agents,
        search=search,
        budget=WorkflowBudget(max_revision_passes=1),
    )

    assert result.status == WorkflowStatus.BUDGET_EXHAUSTED
    assert result.review.decision.value == "revise"
    assert result.revision_passes == 1
    assert [event.node for event in result.trace_events].count("revision") == 1


@pytest.mark.asyncio
async def test_research_more_route_is_bounded_by_research_pass_limit() -> None:
    outputs = deepcopy(OUTPUTS)
    outputs["review-model"]["decision"] = "research_more"
    outputs["review-model"]["unsupported_claims"] = [
        "Find more support for habitat impact."
    ]
    agents, search = _article_agents(outputs)

    result = await generate_article(
        ArticleRequest(topic="Urban gardens"),
        agents=agents,
        search=search,
        budget=WorkflowBudget(max_research_passes=2),
    )

    assert result.status == WorkflowStatus.BUDGET_EXHAUSTED
    assert result.review.decision.value == "research_more"
    assert result.research_passes == 2
    assert [event.node for event in result.trace_events].count("research") == 2


@pytest.mark.asyncio
async def test_call_budget_prevents_an_extra_revision() -> None:
    outputs = deepcopy(OUTPUTS)
    outputs["review-model"]["decision"] = "revise"
    agents, search = _article_agents(outputs)

    result = await generate_article(
        ArticleRequest(topic="Urban gardens"),
        agents=agents,
        search=search,
        budget=WorkflowBudget(max_agent_calls=4),
    )

    assert result.status == WorkflowStatus.BUDGET_EXHAUSTED
    assert result.agent_calls == 4
    assert result.revision_passes == 0


@pytest.mark.asyncio
async def test_profile_seo_requirements_block_approval_when_metadata_is_missing() -> (
    None
):
    agents, search = _article_agents(ENGLISH_OUTPUTS)
    profile = ArticleProfile(
        name="search_guide",
        audience="General readers",
        seo=SEORequirements(primary_keyword="urban gardens"),
    )

    result = await generate_article(
        ArticleRequest(topic="Urban gardens", profile="search_guide"),
        agents=agents,
        search=search,
        profiles={"search_guide": profile},
        budget=WorkflowBudget(max_revision_passes=0),
    )

    assert result.status == WorkflowStatus.BUDGET_EXHAUSTED
    assert result.quality.seo.status.value == "needs_attention"
    assert any(
        finding.category.value == "seo_metadata_missing"
        for finding in result.quality.findings
    )


@pytest.mark.asyncio
async def test_checkpointed_run_resumes_from_a_graph_pause() -> None:
    agents, search = _article_agents(OUTPUTS)
    checkpointer = InMemorySaver()
    budget = WorkflowBudget(max_research_passes=3)
    graph = build_article_workflow(
        agents,
        search=search,
        budget=budget,
        checkpointer=checkpointer,
        interrupt_before=("review",),
    )
    run_config = {"configurable": {"thread_id": "resume-test"}}
    initial_state = {
        "request": ArticleRequest(topic="Urban gardens").model_dump(mode="json"),
        "workflow_budget": budget.model_dump(mode="json"),
        "agent_calls": 0,
        "research_passes": 0,
        "revision_passes": 0,
        "total_tokens": 0,
        "trace_id": "resume-test",
        "trace_events": [],
    }

    paused = await graph.ainvoke(initial_state, config=run_config)
    with pytest.raises(ValueError, match="same workflow budget"):
        await resume_article_workflow(
            agents=agents,
            search=search,
            checkpointer=checkpointer,
            thread_id="resume-test",
            budget=WorkflowBudget(),
        )

    resumed = await resume_article_workflow(
        agents=agents,
        search=search,
        checkpointer=checkpointer,
        thread_id="resume-test",
    )

    assert "draft" in paused
    assert "review" not in paused
    assert resumed.status == WorkflowStatus.APPROVED
    assert resumed.agent_calls == 4


@pytest.mark.asyncio
async def test_agent_failure_is_logged_and_propagates(caplog) -> None:
    agents, search = _article_agents(OUTPUTS, fail_research=True)

    with pytest.raises(RuntimeError, match="deterministic fake provider failure"):
        await generate_article(
            ArticleRequest(topic="Urban gardens"),
            agents=agents,
            search=search,
        )

    assert "ContentForge agent execution failed" in caplog.text
    assert "Urban gardens" not in caplog.text
