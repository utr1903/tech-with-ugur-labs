"""What the harness reads back from Hermes about a run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCall:
    """One tool the agent called during a run, as the event stream saw it."""

    name: str
    preview: str
    error: bool


@dataclass(frozen=True)
class RunResult:
    """A finished run: final answer, tools used and token usage."""

    run_id: str
    status: str
    output: str
    tool_calls: tuple[ToolCall, ...]
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class ToolResult:
    """The full result a tool returned to the agent, from the session log."""

    name: str
    content: str
