"""End-to-end article workflow test with PydanticAI's deterministic fake model."""

from copy import deepcopy

import pytest
from pydantic_ai.models import Model
from pydantic_ai.models.test import TestModel

from contentforge.agents import build_article_agents
from contentforge.config import ContentForgeConfig, ProviderInstanceConfig
from contentforge.integrations import ProviderIntegration
from contentforge.schemas import ArticleRequest, ResearchSource
from contentforge.workflows import generate_article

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


class FakeSearch:
    """Return one known source so the researcher tool path is deterministic."""

    async def search(self, query: str, *, limit: int) -> list[ResearchSource]:
        del query, limit
        return [
            ResearchSource(
                id="source-1",
                title="Urban gardens report",
                url="https://example.test/gardens",
                publisher="Example Institute",
            )
        ]


@pytest.mark.parametrize(
    ("language", "topic", "outputs"),
    [("fa", "باغ‌های شهری", OUTPUTS), ("en", "Urban gardens", ENGLISH_OUTPUTS)],
)
@pytest.mark.asyncio
async def test_full_workflow_runs_with_fake_models(language, topic, outputs) -> None:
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
    agents = build_article_agents(
        config,
        integrations={"fake": integration},
    )

    result = await generate_article(
        ArticleRequest(topic=topic, language=language),
        agents=agents,
        search=FakeSearch(),
    )

    assert result.research.language == language
    assert result.outline.language == language
    assert result.draft.language == language
    assert result.review.decision.value == "approved"
    assert result.research.findings[0].source_ids == ("source-1",)
