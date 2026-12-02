"""Asks the private SearXNG instance for web results over its JSON API.

SearXNG lives on the internal Docker network and is a fixed, trusted backend,
so this client talks to it directly. The URLs it returns are only listed, never
fetched here: read_url runs them through the SSRF guard like any other URL.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import httpx

from app.errors import SearchError
from app.logging_setup import Logger
from app.settings import Settings

MIN_RESULTS = 1
MAX_RESULTS = 10


@dataclass(frozen=True)
class SearchHit:
    """One search result as the agent sees it."""

    title: str
    url: str
    snippet: str


def _text(item: dict[str, Any], key: str) -> str:
    value = item.get(key)
    return value.strip() if isinstance(value, str) else ""


def _hits(items: Iterable[object], limit: int) -> tuple[SearchHit, ...]:
    """Keeps http(s) results with a URL, first occurrence only, up to `limit`."""
    hits: list[SearchHit] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        url = _text(item, "url")
        if not url.startswith(("http://", "https://")) or url in seen:
            continue
        seen.add(url)
        hits.append(
            SearchHit(
                title=_text(item, "title"),
                url=url,
                snippet=_text(item, "content"),
            )
        )
        if len(hits) == limit:
            break
    return tuple(hits)


def _results(response: httpx.Response) -> list[object]:
    """The `results` list of a SearXNG reply, or SearchError."""
    if response.status_code != httpx.codes.OK:
        raise SearchError(f"SearXNG answered HTTP {response.status_code}")
    try:
        payload: object = response.json()
    except ValueError as err:
        raise SearchError("SearXNG answered with something that is not JSON") from err
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        raise SearchError("SearXNG reply has no results list")
    return results


def search(
    query: str,
    *,
    max_results: int,
    settings: Settings,
    client: httpx.Client,
    log: Logger,
) -> tuple[SearchHit, ...]:
    """Runs one query and returns at most `max_results` (clamped to 1..10) hits."""
    limit = min(max(max_results, MIN_RESULTS), MAX_RESULTS)
    try:
        log.info("Searching...", query=query, max_results=limit)
        response = client.get(
            f"{settings.searxng_url.rstrip('/')}/search",
            params={"q": query, "format": "json", "safesearch": "0"},
            timeout=settings.fetch_timeout_s,
        )
        hits = _hits(_results(response), limit)
    except httpx.HTTPError as err:
        log.exception("Searching failed.", query=query, max_results=limit)
        raise SearchError(
            f"SearXNG could not be reached: {type(err).__name__}"
        ) from err
    except Exception:
        log.exception("Searching failed.", query=query, max_results=limit)
        raise
    else:
        log.info("Searching succeeded.", query=query, hits=len(hits))
        return hits
