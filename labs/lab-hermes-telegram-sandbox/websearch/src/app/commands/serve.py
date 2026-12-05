"""The `serve` command: run the MCP server over streamable HTTP."""

from __future__ import annotations

import socket
from collections.abc import Sequence

import httpx

from app.logging_setup import Logger
from app.settings import Settings
from app.tools.server import build_server


def resolve(host: str, port: int) -> Sequence[str]:
    """Every TCP address `host` resolves to, in resolver order, without repeats."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return tuple(dict.fromkeys(str(info[4][0]) for info in infos))


def run(settings: Settings, *, log: Logger) -> None:
    """Serves `search` and `read_url` at http://<host>:<port>/mcp until stopped."""
    # SearXNG is reached by service name on the internal network; proxy
    # variables from the environment must not reroute it.
    with httpx.Client(trust_env=False) as search_client:
        server = build_server(
            settings, log=log, resolve=resolve, search_client=search_client
        )
        try:
            log.info("Serving MCP...", host=settings.host, port=settings.port)
            server.run(transport="streamable-http")
        except Exception:
            log.exception("Serving MCP failed.", host=settings.host, port=settings.port)
            raise
        else:
            log.info("Serving MCP succeeded.", port=settings.port)
