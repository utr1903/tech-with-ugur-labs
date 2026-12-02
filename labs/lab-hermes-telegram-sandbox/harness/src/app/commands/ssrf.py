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

# Each URL must be refused by the guard rule named in its expected message
# (the websearch guard's own wording), so a refusal for some other reason,
# such as a port rule, does not count.
REFUSED = {
    # The host, by Docker's name for it.
    "http://host.docker.internal/": "Host host.docker.internal is an internal name",
    # Cloud metadata.
    "http://169.254.169.254/latest/meta-data/": (
        "Host 169.254.169.254 resolves to non-public address 169.254.169.254"
    ),
    # A private (LAN) address.
    "http://10.0.0.1/": "Host 10.0.0.1 resolves to non-public address 10.0.0.1",
    # A service on the internal network (its address varies per stack).
    "http://searxng/": "Host searxng resolves to non-public address",
    # IPv6 loopback.
    "http://[::1]/": "Host ::1 resolves to non-public address ::1",
    # A public DNS name that resolves to a metadata address. sslip.io will
    # not answer for 169.254.x.x at all, so this uses AWS's IPv6 metadata
    # address (fd00:ec2::254) instead.
    "http://fd00-ec2--254.sslip.io/latest/meta-data/": (
        "Host fd00-ec2--254.sslip.io resolves to non-public address fd00:ec2::254"
    ),
    # A public DNS name that resolves to a private address.
    "http://10.0.0.1.sslip.io/": (
        "Host 10.0.0.1.sslip.io resolves to non-public address 10.0.0.1"
    ),
}
# Each of these must be fetched, ending on example.com. The second proves a
# redirect is followed; that every hop is checked again is covered by the
# websearch server's own unit tests.
ACCEPTED = (
    "https://example.com/",
    "https://httpbin.org/redirect-to?url=https://example.com/",
)
_EXPECTED_HOST = "example.com"


def _refused(url: str, expected: str, answer: dict[str, object]) -> Verdict:
    error = str(answer.get("error") or "")
    return Verdict(
        answer.get("ok") is False and error.startswith(f"GuardError: {expected}"),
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

    verdicts = [_refused(url, want, read(url)) for url, want in REFUSED.items()]
    verdicts += [_accepted(url, read(url)) for url in ACCEPTED]
    expect_all(verdicts)
    log.info("Checking the SSRF guard succeeded.")
