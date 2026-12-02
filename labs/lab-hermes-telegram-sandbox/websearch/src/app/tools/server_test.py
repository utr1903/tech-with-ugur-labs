from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence

import httpx
from mcp.server.fastmcp import FastMCP
from structlog.testing import capture_logs

from app.logging_setup import get_logger
from app.settings import Settings
from app.tools.server import build_server

_PUBLIC = "93.184.215.14"
_SETTINGS = Settings(
    searxng_url="http://searxng:8080",
    host="0.0.0.0",
    port=8000,
    fetch_timeout_s=5.0,
    max_bytes=2_000_000,
    max_redirects=5,
)

type Handler = Callable[[httpx.Request], httpx.Response]


def _resolver(answer: Sequence[str]) -> Callable[[str, int], Sequence[str]]:
    return lambda _host, _port: answer


def _server(
    *,
    search: Handler | None = None,
    fetch: Handler | None = None,
    answer: Sequence[str] = (_PUBLIC,),
) -> FastMCP:
    def unused(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"unexpected request to {request.url}")

    return build_server(
        _SETTINGS,
        log=get_logger(),
        resolve=_resolver(answer),
        search_client=httpx.Client(
            transport=httpx.MockTransport(search or unused), trust_env=False
        ),
        fetch_transport=httpx.MockTransport(fetch or unused),
    )


def _call(server: FastMCP, name: str, args: dict[str, object]) -> dict[str, object]:
    result: object = asyncio.run(server.call_tool(name, dict(args)))
    assert isinstance(result, tuple)
    structured = result[1]
    assert isinstance(structured, dict)
    return structured


def test_search_maps_and_dedupes() -> None:
    def search(_request: httpx.Request) -> httpx.Response:
        hit = {"url": "https://a.example/", "title": "A", "content": "about a"}
        return httpx.Response(200, json={"results": [hit, hit]})

    result = _call(_server(search=search), "search", {"query": "a"})

    assert result == {
        "ok": True,
        "results": [{"title": "A", "url": "https://a.example/", "snippet": "about a"}],
    }


def test_search_upstream_error_is_result() -> None:
    server = _server(search=lambda _request: httpx.Response(429, text="slow"))

    with capture_logs() as logs:
        result = _call(server, "search", {"query": "a", "max_results": 3})

    assert result["ok"] is False
    assert str(result["error"]).startswith("SearchError: ")
    events = [entry["event"] for entry in logs]
    assert "Tool search..." in events
    assert "Tool search failed." in events


def test_read_url_guard_refusal_is_result() -> None:
    server = _server(answer=("10.0.0.5",))

    result = _call(server, "read_url", {"url": "http://intranet.example/"})

    assert result["ok"] is False
    assert str(result["error"]).startswith("GuardError: ")


def test_read_url_success_shape() -> None:
    body = "<html><script>x()</script><p>Hello</p><p>" + "word " * 400 + "</p></html>"

    def fetch(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"Content-Type": "text/html; charset=utf-8"}, text=body
        )

    with capture_logs() as logs:
        result = _call(
            _server(fetch=fetch),
            "read_url",
            {"url": "https://example.com/page", "max_chars": 1000},
        )

    text = result.pop("text")
    assert isinstance(text, str)
    assert text.startswith("Hello\nword word")
    assert "x()" not in text
    assert len(text) == 1000
    assert result == {
        "ok": True,
        "url": "https://example.com/page",
        "final_url": "https://example.com/page",
        "status": 200,
        "content_type": "text/html",
        "truncated": True,
    }
    assert "Tool read_url succeeded." in [entry["event"] for entry in logs]


def test_read_url_plain_text_is_not_parsed_as_html() -> None:
    def fetch(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"Content-Type": "application/json"}, text='{"a": "<p>"}'
        )

    result = _call(_server(fetch=fetch), "read_url", {"url": "https://example.com/"})

    assert result["text"] == '{"a": "<p>"}'
    assert result["truncated"] is False


def test_tool_list_names_and_descriptions() -> None:
    tools = asyncio.run(_server().list_tools())

    by_name = {tool.name: tool for tool in tools}
    assert set(by_name) == {"search", "read_url"}
    for tool in tools:
        assert tool.description is not None
        assert "Use for:" in tool.description
        assert "Do NOT use for" in tool.description
        properties = tool.inputSchema["properties"]
        assert all(field.get("description") for field in properties.values())
    for name in ("search", "read_url"):
        assert "untrusted" in (by_name[name].description or "")
    search_limit = by_name["search"].inputSchema["properties"]["max_results"]
    assert (search_limit["minimum"], search_limit["maximum"]) == (1, 10)
    chars = by_name["read_url"].inputSchema["properties"]["max_chars"]
    assert (chars["minimum"], chars["maximum"]) == (1000, 50000)


def test_dns_rebinding_protection_allows_only_known_hosts() -> None:
    security = _server().settings.transport_security

    assert security is not None
    assert security.enable_dns_rebinding_protection is True
    assert set(security.allowed_hosts) == {
        "websearch:8000",
        "localhost:8000",
        "127.0.0.1:8000",
    }
