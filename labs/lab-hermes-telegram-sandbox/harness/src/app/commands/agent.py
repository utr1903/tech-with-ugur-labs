"""The `agent` command: the agent searches the web and reads a page.

Everything is judged from what the agent actually did (its tool calls and
the results the tools gave it), never from how it words its answer.
"""

from __future__ import annotations

from app.checks.tool_json import tool_json
from app.checks.urls import answer_cites_result
from app.hermes.client import HermesClient
from app.logging_setup import Logger
from app.output import write_line
from app.verdict import Verdict, expect_all

SEARCH = "mcp__websearch__search"
READ_URL = "mcp__websearch__read_url"
PROMPT = (
    "Find the latest release of the open-source Hermes Agent by Nous Research. "
    "You MUST call the search tool first, then read_url on the most relevant "
    "result. Answer with the version and the URL you read."
)
_ATTEMPTS = 2


def _ok_results(hermes: HermesClient, run_id: str, tool: str) -> list[str]:
    """The text of every call to `tool` in the run that returned ok: true."""
    return [
        result.content
        for result in hermes.tool_results(run_id)
        if result.name == tool
        and (parsed := tool_json(result.content)) is not None
        and parsed.get("ok") is True
    ]


def _attempt(hermes: HermesClient) -> list[Verdict]:
    result = hermes.wait_run(hermes.start_run(PROMPT))
    called = [call.name for call in result.tool_calls]
    pages = _ok_results(hermes, result.run_id, READ_URL)
    hits = _ok_results(hermes, result.run_id, SEARCH)
    return [
        Verdict(
            SEARCH in called,
            "the agent called the search tool",
            f"tool calls: {', '.join(called) or 'none'}",
        ),
        Verdict(
            bool(pages),
            "read_url fetched a page for the agent",
            f"{called.count(READ_URL)} read_url call(s), {len(pages)} returned a page",
        ),
        Verdict(
            answer_cites_result(result.output, pages + hits),
            "the answer cites a URL the tools returned",
            f"answer {result.output.strip()[:120]!r}",
        ),
    ]


def run(*, hermes: HermesClient, log: Logger) -> None:
    """One agent run; if it does not prove web access, one retry, then judge."""
    log.info("Checking web access from the agent...", attempts=_ATTEMPTS)
    for attempt in range(1, _ATTEMPTS + 1):
        verdicts = _attempt(hermes)
        failed = [v.label for v in verdicts if not v.ok]
        if not failed or attempt == _ATTEMPTS:
            break
        # Search engines throttle and models wander; one retry, said out loud.
        log.warning("Agent run did not prove web access, retrying.", failed=failed)
        write_line(f"RETRY  first run did not prove it ({'; '.join(failed)})")
    expect_all(verdicts)
    log.info("Checking web access from the agent succeeded.", attempt=attempt)
