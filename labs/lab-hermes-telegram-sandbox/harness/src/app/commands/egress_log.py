"""The `egress-log` command: Squid only ever tunnelled to the allowlist.

The proxy's access log is the record of every attempt to leave the box.
It must show no tunnel to anything but the two allowed hosts, and at least
one refusal, which proves the log is the real, live one and that the
deny rule fires.
"""

from __future__ import annotations

from collections import Counter

from app.checks.squid import SquidEntry, parse_log, violations
from app.errors import EgressLogError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.verdict import Verdict, expect_all

ALLOWED_HOSTS = ("bedrock-runtime.us-east-1.amazonaws.com", "api.telegram.org")
_SHOWN = 5


def _read(settings: Settings, *, log: Logger) -> tuple[SquidEntry, ...]:
    try:
        log.info("Reading the egress log...", path=str(settings.egress_log))
        entries = parse_log(settings.egress_log.read_text())
    except (OSError, EgressLogError) as err:
        log.exception("Reading the egress log failed.", path=str(settings.egress_log))
        raise EgressLogError(f"cannot read {settings.egress_log}: {err}") from err
    else:
        log.info("Reading the egress log succeeded.", entries=len(entries))
        return entries


def _summary(entries: tuple[SquidEntry, ...]) -> None:
    counts = Counter(f"{e.result}/{e.status} {e.method} {e.target}" for e in entries)
    write_line(f"{len(entries)} requests in the egress log:")
    for line, count in counts.most_common():
        write_line(f"  {count:>5}  {line}")


def run(settings: Settings, *, log: Logger) -> None:
    """Prints what left (or tried to), then judges it."""
    entries = _read(settings, log=log)
    _summary(entries)
    bad = violations(entries, ALLOWED_HOSTS)
    denied = [e for e in entries if e.result.startswith("TCP_DENIED")]
    expect_all(
        [
            Verdict(
                not bad,
                "Squid only let traffic through to allowlisted hosts",
                "none elsewhere"
                if not bad
                else "; ".join(
                    f"{e.result}/{e.status} {e.target}" for e in bad[:_SHOWN]
                ),
            ),
            Verdict(
                bool(denied),
                "Squid denied at least one request",
                f"{len(denied)} denied, e.g. "
                + ", ".join(sorted({e.target for e in denied})[:_SHOWN])
                if denied
                else "no denied entries",
            ),
        ]
    )
