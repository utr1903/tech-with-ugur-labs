"""The `check` command: is the stack up, on the right model, with its tools?"""

from __future__ import annotations

from collections.abc import Callable

from app.hermes.client import HermesClient
from app.logging_setup import Logger
from app.settings import Settings
from app.verdict import expect

type ToolLister = Callable[[str], tuple[str, ...]]

_PROMPT = "Reply with the single word: ready"
_TOOLS = frozenset({"search", "read_url"})


def run(
    settings: Settings, *, hermes: HermesClient, list_tools: ToolLister, log: Logger
) -> None:
    """Four assertions, in order; the first that fails stops the command."""
    log.info("Checking the stack...", hermes_url=settings.hermes_url)
    health = hermes.health()
    version = health.get("version")
    expect(
        health.get("status") == "ok" and version == settings.expected_version,
        "Hermes is healthy and on the pinned version",
        detail=f"status {health.get('status')}, version {version}, "
        f"expected {settings.expected_version}",
    )

    result = hermes.wait_run(hermes.start_run(_PROMPT), timeout_s=180)
    expect(
        # Hermes reports run.completed even when the model call failed: the
        # error text becomes the output and no tokens are counted.
        "ready" in result.output.lower() and result.output_tokens > 0,
        "a tiny agent run completes",
        detail=f"answer {result.output.strip()[:40]!r}, "
        f"{result.input_tokens} in / {result.output_tokens} out tokens",
    )

    model = hermes.session_model(result.run_id)
    expect(
        model == settings.model_id,
        "the run used the configured model",
        detail=f"session model {model}, expected {settings.model_id}",
    )

    tools = list_tools(settings.websearch_url)
    expect(
        set(tools) >= _TOOLS,
        "the websearch MCP server offers its tools",
        detail=f"tools {', '.join(sorted(tools))}",
    )
    log.info("Checking the stack succeeded.", model=model, tools=list(tools))
