"""Optional Tavily adapter tests use a fake async SDK client."""

import pytest

from contentforge.tools import TavilyResearchSearch


class FakeTavilyClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int, bool]] = []
        self.closed = False

    async def search(
        self,
        query: str,
        *,
        max_results: int,
        include_raw_content: bool = False,
        **kwargs: object,
    ) -> dict[str, object]:
        del kwargs
        self.calls.append((query, max_results, include_raw_content))
        return {
            "results": [
                {
                    "title": "Gardens",
                    "url": "https://example.test/gardens",
                    "domain": "example.test",
                    "content": "A" * 20,
                    "published_date": "2026-01-02",
                },
                {
                    "title": "Duplicate",
                    "url": "https://example.test/gardens",
                    "content": "duplicate",
                },
            ]
        }

    async def close(self) -> None:
        self.closed = True


@pytest.mark.asyncio
async def test_tavily_maps_and_bounds_results_without_owning_injected_client() -> None:
    client = FakeTavilyClient()
    search = TavilyResearchSearch(client=client, max_snippet_chars=8)

    sources = await search.search("urban gardens", limit=1)
    await search.aclose()

    assert client.calls == [("urban gardens", 1, False)]
    assert len(sources) == 1
    assert sources[0].publisher == "example.test"
    assert sources[0].snippet == "A" * 8
    assert not client.closed
