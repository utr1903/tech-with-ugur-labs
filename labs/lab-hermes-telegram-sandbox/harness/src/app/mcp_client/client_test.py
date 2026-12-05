from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from mcp import ClientSession
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session
from structlog.testing import capture_logs

from app.errors import McpError
from app.logging_setup import get_logger
from app.mcp_client.client import Connector, call_tool, list_tools

_URL = "http://websearch:8000/mcp"


def _server() -> FastMCP:
    server = FastMCP("test")

    @server.tool(name="search")
    def search(query: str) -> dict[str, object]:
        """Echoes the query back as a structured result."""
        return {"ok": True, "query": query}

    @server.tool(name="read_url", structured_output=False)
    def read_url(url: str) -> str:
        """Returns unstructured, non-JSON text only."""
        return f"read {url}"

    @server.tool(name="explode")
    def explode() -> dict[str, object]:
        """Always fails inside the tool."""
        raise ValueError("boom")

    return server


def _in_process(server: FastMCP) -> Connector:
    @asynccontextmanager
    async def connect(url: str) -> AsyncIterator[ClientSession]:
        assert url == _URL
        async with create_connected_server_and_client_session(server) as session:
            yield session

    return connect


def test_list_tools_returns_names() -> None:
    names = list_tools(_URL, log=get_logger(), connect=_in_process(_server()))

    assert set(names) == {"search", "read_url", "explode"}


def test_call_tool_returns_structured_content() -> None:
    with capture_logs() as logs:
        result = call_tool(
            _URL,
            "search",
            {"query": "hermes"},
            log=get_logger(),
            connect=_in_process(_server()),
        )

    assert result == {"ok": True, "query": "hermes"}
    assert [e["event"] for e in logs] == [
        "Calling MCP tool...",
        "Calling MCP tool succeeded.",
    ]


def test_call_tool_without_structured_content_raises() -> None:
    with pytest.raises(McpError, match="read_url"):
        call_tool(
            _URL,
            "read_url",
            {"url": "https://example.com"},
            log=get_logger(),
            connect=_in_process(_server()),
        )


def test_call_tool_error_result_raises() -> None:
    with pytest.raises(McpError, match="boom"):
        call_tool(_URL, "explode", {}, log=get_logger(), connect=_in_process(_server()))


def test_unreachable_server_raises() -> None:
    with pytest.raises(McpError):
        list_tools("http://127.0.0.1:9/mcp", log=get_logger())
