"""Optional Tavily adapter implementing ContentForge's research search protocol."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from importlib import import_module
from typing import Protocol, cast

from pydantic import SecretStr, ValidationError

from contentforge.exceptions import SearchIntegrationError
from contentforge.schemas import ResearchSource


class TavilyAsyncSearchClient(Protocol):
    """Minimal surface used from the optional Tavily async SDK client."""

    async def search(
        self,
        query: str,
        *,
        max_results: int,
        include_raw_content: bool = False,
        **kwargs: object,
    ) -> dict[str, object]:
        """Search the web and return Tavily's result mapping."""

    async def close(self) -> None:
        """Close SDK-owned network resources."""


class TavilyResearchSearch:
    """Adapt Tavily search results to ContentForge research source contracts.

    Install the optional ``search-tavily`` extra to construct a client from an API
    key. An already configured async SDK client can be injected by the host; its
    lifecycle remains host-owned.
    """

    def __init__(
        self,
        *,
        api_key: SecretStr | str | None = None,
        client: TavilyAsyncSearchClient | None = None,
        max_snippet_chars: int = 4000,
    ) -> None:
        if max_snippet_chars < 1:
            raise ValueError("max_snippet_chars must be positive.")
        if client is not None:
            self._client = client
            self._owns_client = False
            self._max_snippet_chars = max_snippet_chars
            return
        if api_key is None:
            raise ValueError("api_key or an injected Tavily client is required.")
        try:
            tavily_module = import_module("tavily")
        except ImportError as exc:
            raise SearchIntegrationError(
                "Tavily search requires the optional 'search-tavily' extra."
            ) from exc
        client_factory = getattr(tavily_module, "AsyncTavilyClient", None)
        if not callable(client_factory):
            raise SearchIntegrationError(
                "The installed Tavily SDK does not expose AsyncTavilyClient."
            )
        key_value = (
            api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        )
        self._client = cast(
            TavilyAsyncSearchClient,
            client_factory(api_key=key_value),
        )
        self._owns_client = True
        self._max_snippet_chars = max_snippet_chars

    async def search(self, query: str, *, limit: int) -> list[ResearchSource]:
        """Return bounded, validated source records with provider snippets."""
        if limit < 1:
            raise ValueError("limit must be positive.")
        response = await self._client.search(
            query,
            max_results=limit,
            include_raw_content=False,
        )
        raw_results = response.get("results", [])
        if not isinstance(raw_results, list):
            raise SearchIntegrationError("Tavily returned a non-list results field.")

        sources: list[ResearchSource] = []
        seen_urls: set[str] = set()
        for raw_result in raw_results[:limit]:
            if not isinstance(raw_result, Mapping):
                continue
            url = raw_result.get("url")
            title = raw_result.get("title")
            if (
                not isinstance(url, str)
                or not url
                or not isinstance(title, str)
                or not title
            ):
                continue
            if url in seen_urls:
                continue
            seen_urls.add(url)
            content = raw_result.get("content")
            domain = raw_result.get("domain")
            published_date = raw_result.get("published_date")
            source_id = f"tavily-{hashlib.sha256(url.encode()).hexdigest()[:16]}"
            try:
                sources.append(
                    ResearchSource.model_validate(
                        {
                            "id": source_id,
                            "title": title,
                            "url": url,
                            "publisher": domain if isinstance(domain, str) else None,
                            "published_at": (
                                published_date
                                if isinstance(published_date, str)
                                else None
                            ),
                            "snippet": (
                                content[: self._max_snippet_chars]
                                if isinstance(content, str)
                                else None
                            ),
                        }
                    )
                )
            except ValidationError:
                continue
        return sources

    async def aclose(self) -> None:
        """Close a client created by this adapter; leave injected clients alone."""
        if self._owns_client:
            await self._client.close()
