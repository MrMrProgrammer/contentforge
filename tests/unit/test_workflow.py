"""Deterministic tests for the initial LangGraph workflow skeleton."""

import pytest

from contentforge.schemas import ArticleRequest
from contentforge.workflows import build_article_workflow, prepare_article_request


@pytest.mark.asyncio
async def test_workflow_skeleton_prepares_request_without_llm() -> None:
    request = ArticleRequest(topic="A test topic", audience="Developers")

    receipt = await prepare_article_request(request)

    assert receipt.status == "prepared"
    assert receipt.request == request


def test_compiled_workflow_accepts_structured_state() -> None:
    graph = build_article_workflow()
    result = graph.invoke({"request": ArticleRequest(topic="Another topic")})

    assert result["receipt"].status == "prepared"
