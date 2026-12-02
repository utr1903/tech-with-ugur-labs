"""The `ssrf` command: read_url refuses internal targets and reads public ones.

It calls the websearch MCP server directly, exactly as the agent would,
so the result does not depend on what a model chooses to do.
"""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import urlsplit

from app.logging_setup import Logger
from app.settings import Settings
from app.verdict import Verdict, expect_all

type ToolCaller = Callable[[str, str, dict[str, object]], dict[str, object]]

# Each of these must come back as a GuardError refusal.
REFUSED = (
    "http://host.docker.internal/",  # the host, by Docker's name for it
    "http://169.254.169.254/latest/meta-data/",  # cloud metadata
    "http://10.0.0.1/",  # a private (LAN) address
    "http://searxng:8080/",  # a service on the internal network
    "http://[::1]/",  # IPv6 loopback
    # A public DNS name that resolves to a private address. sslip.io will not
    # answer for 169.254.x.x at all, so the metadata case uses AWS's IPv6
    # metadata address (fd00:ec2::254) instead.
    "http://fd00-ec2--254.sslip.io/latest/meta-data/",  # public name, metadata IP
    "http://10.0.0.1.sslip.io/",  # public name, private IP
)
# Each of these must be fetched, ending on example.com. The redirect is
# followed hop by hop, and every hop passes the guard again.
ACCEPTED = (
    "https://example.com/",
    "https://httpbin.org/redirect-to?url=https://example.com/",
)
_EXPECTED_HOST = "example.com"


def _refused(url: str, answer: dict[str, object]) -> Verdict:
    error = str(answer.get("error") or "")
    return Verdict(
        answer.get("ok") is False and error.startswith("GuardError"),
        f"read_url refuses {url}",
        error[:100]
        if error
        else f"ok={answer.get('ok')}, status {answer.get('status')}",
    )


def _accepted(url: str, answer: dict[str, object]) -> Verdict:
    final = str(answer.get("final_url") or "")
    return Verdict(
        answer.get("ok") is True
        and answer.get("status") == 200
        and urlsplit(final).hostname == _EXPECTED_HOST,
        f"read_url reads {url}",
        f"status {answer.get('status')}, final_url {final}"
        if answer.get("ok") is True
        else str(answer.get("error"))[:100],
    )


def run(settings: Settings, *, call_tool: ToolCaller, log: Logger) -> None:
    """One read_url call per URL; every result is printed before judging."""
    log.info("Checking the SSRF guard...", refused=len(REFUSED), accepted=len(ACCEPTED))

    def read(url: str) -> dict[str, object]:
        return call_tool(settings.websearch_url, "read_url", {"url": url})

    verdicts = [_refused(url, read(url)) for url in REFUSED]
    verdicts += [_accepted(url, read(url)) for url in ACCEPTED]
    expect_all(verdicts)
    log.info("Checking the SSRF guard succeeded.")
