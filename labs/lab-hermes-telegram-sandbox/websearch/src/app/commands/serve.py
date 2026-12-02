"""The `serve` command. Replaced once the MCP server exists."""

from __future__ import annotations

from app.errors import ConfigError
from app.logging_setup import Logger
from app.settings import Settings


def run(settings: Settings, *, log: Logger) -> None:
    """Starts the MCP server."""
    log.info("Serving requested.", port=settings.port)
    raise ConfigError("serve is not implemented yet")
