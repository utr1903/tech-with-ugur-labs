from __future__ import annotations

import httpx
import pytest

from app.errors import SearchError
from app.logging_setup import get_logger
from app.search.searxng import SearchHit, search
from app.settings import Settings

_SETTINGS = Settings(
    searxng_url="http://searxng:8080",
    host="0.0.0.0",
    port=8000,
    fetch_timeout_s=5.0,
    max_bytes=2_000_000,
    max_redirects=5,
)


def _client(handler: httpx.MockTransport) -> httpx.Client:
    return httpx.Client(transport=handler, trust_env=False)


def _results(*items: dict[str, str]) -> httpx.MockTransport:
    return httpx.MockTransport(
        lambda _request: httpx.Response(200, json={"results": list(items)})
    )


def _hit(url: str, title: str = "T", content: str = "S") -> dict[str, str]:
    return {"url": url, "title": title, "content": content}


def test_search_maps_and_dedupes() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "results": [
                    _hit("https://a.example/1", "One", "first"),
                    _hit("https://a.example/1", "One again", "dup"),
                    _hit("ftp://files.example/x"),
                    {"title": "no url"},
                    _hit("http://b.example/2", "Two", "second"),
                ]
            },
        )

    hits = search(
        "kimi release",
        max_results=5,
        settings=_SETTINGS,
        client=_client(httpx.MockTransport(handler)),
        log=get_logger(),
    )

    assert hits == (
        SearchHit(title="One", url="https://a.example/1", snippet="first"),
        SearchHit(title="Two", url="http://b.example/2", snippet="second"),
    )
    request = seen[0]
    assert request.url.host == "searxng"
    assert request.url.path == "/search"
    assert dict(request.url.params) == {
        "q": "kimi release",
        "format": "json",
        "safesearch": "0",
    }


@pytest.mark.parametrize(("asked", "expected"), [(3, 3), (0, 1), (50, 10)])
def test_search_caps_results(asked: int, expected: int) -> None:
    transport = _results(*(_hit(f"https://x.example/{i}") for i in range(20)))

    hits = search(
        "q",
        max_results=asked,
        settings=_SETTINGS,
        client=_client(transport),
        log=get_logger(),
    )

    assert len(hits) == expected


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(429, text="slow down"),
        httpx.Response(200, text="<html>not json</html>"),
        httpx.Response(200, json={"results": "nope"}),
        httpx.Response(200, json=["not", "an", "object"]),
    ],
)
def test_search_unusable_reply_raises(response: httpx.Response) -> None:
    transport = httpx.MockTransport(lambda _request: response)

    with pytest.raises(SearchError):
        search(
            "q",
            max_results=5,
            settings=_SETTINGS,
            client=_client(transport),
            log=get_logger(),
        )


def test_search_connection_failure_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(SearchError):
        search(
            "q",
            max_results=5,
            settings=_SETTINGS,
            client=_client(httpx.MockTransport(handler)),
            log=get_logger(),
        )
