"""The app's exception hierarchy. Every deliberate failure is one of these."""

from __future__ import annotations


class LabError(Exception):
    """Base class for every failure this app raises on purpose."""


class ConfigError(LabError):
    """An environment setting is missing or invalid."""


class HermesError(LabError):
    """The Hermes API returned something unusable, or a run failed."""


class McpError(LabError):
    """An MCP server call failed or returned something unusable."""


class BedrockError(LabError):
    """Bedrock could not be reached or returned something unusable."""


class CheckFailedError(LabError):
    """An assertion an end-to-end check makes did not hold."""


class EgressLogError(LabError):
    """The egress proxy's access log is missing, unreadable or malformed."""
