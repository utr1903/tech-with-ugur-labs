"""Parse the egress proxy's access log and find traffic that got out unallowed.

The log format is set in egress/squid.conf:
`%ts.%03tu %>a %Ss/%03>Hs %rm %ru`, for example
`1796230318.175 172.22.0.2 TCP_DENIED/403 CONNECT example.com:443`.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.errors import EgressLogError

_FIELDS = 5
_DEFAULT_PORTS = {"http": 80, "https": 443}
_ALLOWED_PORT = 443


@dataclass(frozen=True)
class SquidEntry:
    """One proxied request: when, from whom, what Squid did, and to where."""

    ts: float
    client: str
    result: str
    status: int
    method: str
    target: str


def _entry(line: str, number: int) -> SquidEntry:
    fields = line.split()
    if len(fields) != _FIELDS:
        raise EgressLogError(f"line {number} has {len(fields)} fields: {line[:120]!r}")
    ts, client, outcome, method, target = fields
    result, _, status = outcome.partition("/")
    try:
        return SquidEntry(float(ts), client, result, int(status), method, target)
    except ValueError as err:
        raise EgressLogError(f"line {number} is malformed: {line[:120]!r}") from err


def parse_log(text: str) -> tuple[SquidEntry, ...]:
    """Every entry in the log; a malformed line raises rather than being skipped."""
    return tuple(
        _entry(line, number)
        for number, line in enumerate(text.splitlines(), start=1)
        if line.strip()
    )


def _denied(entry: SquidEntry) -> bool:
    """Squid refused it (or never got as far as connecting).

    The status alone does not count: a TCP_MISS/503 or TCP_TUNNEL/502 means
    Squid did try to connect to the far end.
    """
    return entry.result.startswith(("TCP_DENIED", "NONE"))


def _host_port(target: str) -> tuple[str | None, int | None]:
    """Host and port of a CONNECT target (`host:port`) or a proxied URL."""
    parts = urlsplit(target if "://" in target else f"//{target}")
    try:
        port = parts.port or _DEFAULT_PORTS.get(parts.scheme)
    except ValueError:
        return None, None
    return parts.hostname, port


def violations(
    entries: Iterable[SquidEntry], allow: Collection[str]
) -> list[SquidEntry]:
    """Entries Squid did not deny, to anything but an allowlisted host on 443."""
    allowed = {host.lower() for host in allow}
    bad = []
    for entry in entries:
        if _denied(entry):
            continue
        host, port = _host_port(entry.target)
        if host not in allowed or port != _ALLOWED_PORT:
            bad.append(entry)
    return bad
