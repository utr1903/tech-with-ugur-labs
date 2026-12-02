"""Call an MCP server's tools directly, the way the agent does, from sync code."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

import anyio
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult, TextContent

from app.errors import McpError
from app.logging_setup import Logger

type Connector = Callable[[str], AbstractAsyncContextManager[ClientSession]]

# Tool calls such as read_url can take a while; give them room.
_TIMEOUT = httpx.Timeout(30.0, read=120.0)


@asynccontextmanager
async def connect_http(url: str) -> AsyncIterator[ClientSession]:
    """An initialized session over streamable HTTP, straight to the server.

    `trust_env=False`: the server sits on the internal network, so proxy
    variables must not send the request to the egress proxy.
    """
    async with (
        httpx.AsyncClient(trust_env=False, timeout=_TIMEOUT) as http,
        streamable_http_client(url, http_client=http) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        yield session


def _text(result: CallToolResult) -> str:
    return "\n".join(
        block.text for block in result.content if isinstance(block, TextContent)
    )


def _structured(name: str, result: CallToolResult) -> dict[str, object]:
    """The tool's JSON object: structured content, else a JSON text block."""
    if result.isError:
        raise McpError(f"tool {name} returned an error: {_text(result)[:300]}")
    if isinstance(result.structuredContent, dict):
        return dict(result.structuredContent)
    try:
        parsed = json.loads(_text(result))
    except json.JSONDecodeError as err:
        raise McpError(f"tool {name} returned no JSON object") from err
    if not isinstance(parsed, dict):
        raise McpError(f"tool {name} returned {type(parsed).__name__}, not an object")
    return parsed


def list_tools(
    url: str, *, log: Logger, connect: Connector = connect_http
) -> tuple[str, ...]:
    """The names of every tool the server offers."""

    async def go() -> tuple[str, ...]:
        async with connect(url) as session:
            listed = await session.list_tools()
        return tuple(tool.name for tool in listed.tools)

    try:
        log.info("Listing MCP tools...", url=url)
        names = anyio.run(go)
    except Exception as err:
        log.exception("Listing MCP tools failed.", url=url)
        raise McpError(f"listing tools at {url} failed") from err
    else:
        log.info("Listing MCP tools succeeded.", url=url, tools=list(names))
        return names


def call_tool(
    url: str,
    name: str,
    args: dict[str, object],
    *,
    log: Logger,
    connect: Connector = connect_http,
) -> dict[str, object]:
    """Calls one tool and returns its JSON object result."""

    async def go() -> CallToolResult:
        async with connect(url) as session:
            return await session.call_tool(name, args)

    try:
        log.info("Calling MCP tool...", url=url, tool=name, args=args)
        result = anyio.run(go)
    except Exception as err:
        log.exception("Calling MCP tool failed.", url=url, tool=name)
        raise McpError(f"calling {name} at {url} failed") from err
    try:
        structured = _structured(name, result)
    except McpError:
        log.exception("Calling MCP tool failed.", url=url, tool=name)
        raise
    log.info("Calling MCP tool succeeded.", tool=name, ok=structured.get("ok"))
    return structured
