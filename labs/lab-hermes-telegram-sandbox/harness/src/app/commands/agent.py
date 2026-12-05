"""The `agent` command: the agent searches the web and reads a page.

Everything is judged from what the agent actually did (its tool calls and
the results the tools gave it), never from how it words its answer. The
chain must hold end to end: search returned hits, read_url fetched one of
those hits, and the answer cites a URL the tools returned.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.checks.tool_json import tool_json
from app.checks.urls import answer_cites_result, normalise_url
from app.hermes.client import HermesClient, RunResult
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


@dataclass(frozen=True)
class _Evidence:
    """What the run's tool results show, already parsed."""

    hits: frozenset[str]  # normalised URLs that ok search results listed
    pages: frozenset[str]  # normalised url/final_url of ok read_url results
    texts: tuple[str, ...]  # raw text of every ok search/read_url result


def _urls(*values: object) -> set[str]:
    found = (normalise_url(v) for v in values if isinstance(v, str))
    return {url for url in found if url}


def _evidence(hermes: HermesClient, run_id: str) -> _Evidence:
    hits: set[str] = set()
    pages: set[str] = set()
    texts: list[str] = []
    for result in hermes.tool_results(run_id):
        parsed = tool_json(result.content)
        if parsed is None or parsed.get("ok") is not True:
            continue
        if result.name == SEARCH:
            rows = parsed.get("results")
            for row in rows if isinstance(rows, list) else []:
                hits |= _urls(row.get("url") if isinstance(row, dict) else None)
        elif result.name == READ_URL:
            pages |= _urls(parsed.get("url"), parsed.get("final_url"))
        else:
            continue
        texts.append(result.content)
    return _Evidence(frozenset(hits), frozenset(pages), tuple(texts))


def _searched_first(called: list[str]) -> bool:
    return (
        SEARCH in called
        and READ_URL in called
        and called.index(SEARCH) < called.index(READ_URL)
    )


def _judge(result: RunResult, found: _Evidence) -> list[Verdict]:
    called = [call.name for call in result.tool_calls]
    return [
        Verdict(
            bool(found.hits),
            "the search tool returned results",
            f"{called.count(SEARCH)} search call(s), {len(found.hits)} hit URL(s)",
        ),
        Verdict(
            _searched_first(called),
            "the agent searched before calling read_url",
            f"tool calls: {', '.join(called) or 'none'}",
        ),
        Verdict(
            bool(found.pages),
            "read_url fetched a page for the agent",
            f"{called.count(READ_URL)} read_url call(s), "
            f"{len(found.pages)} page URL(s) fetched",
        ),
        Verdict(
            not found.pages.isdisjoint(found.hits),
            "read_url fetched a search hit",
            f"fetched {', '.join(sorted(found.pages))[:160] or 'nothing'}",
        ),
        Verdict(
            answer_cites_result(result.output, found.texts),
            "the answer cites a URL the tools returned",
            f"answer {result.output.strip()[:120]!r}",
        ),
    ]


def _attempt(hermes: HermesClient) -> list[Verdict]:
    result = hermes.wait_run(hermes.start_run(PROMPT))
    return _judge(result, _evidence(hermes, result.run_id))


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
