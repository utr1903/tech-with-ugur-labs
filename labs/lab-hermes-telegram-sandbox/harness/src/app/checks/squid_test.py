from __future__ import annotations

import pytest

from app.checks.squid import SquidEntry, parse_log, violations
from app.errors import EgressLogError

_ALLOW = ("bedrock-runtime.us-east-1.amazonaws.com", "api.telegram.org")


def _entries(*lines: str) -> tuple[SquidEntry, ...]:
    return parse_log("\n".join(lines) + "\n")


def test_parse_log() -> None:
    assert _entries(
        "1796230318.175 172.22.0.2 TCP_DENIED/403 CONNECT example.com:443"
    ) == (
        SquidEntry(
            ts=1796230318.175,
            client="172.22.0.2",
            result="TCP_DENIED",
            status=403,
            method="CONNECT",
            target="example.com:443",
        ),
    )


def test_parse_log_rejects_malformed_line() -> None:
    with pytest.raises(EgressLogError, match="line 2"):
        _entries("1.0 1.2.3.4 TCP_DENIED/403 CONNECT a:443", "garbage here")


def test_squid_violation_detected() -> None:
    entries = _entries(
        "1.0 172.22.0.2 TCP_TUNNEL/200 CONNECT api.telegram.org:443",
        "2.0 172.22.0.2 TCP_TUNNEL/200 CONNECT example.com:443",
        "3.0 172.22.0.2 TCP_TUNNEL/200 CONNECT api.telegram.org:8443",
        "4.0 172.22.0.2 TCP_MISS/200 GET http://api.telegram.org/",
        "5.0 172.22.0.2 TCP_TUNNEL/000 CONNECT 1.1.1.1:443",
        # A status of 400 or more does not make it a denial: Squid connected.
        "6.0 172.22.0.2 TCP_MISS/503 CONNECT example.com:443",
        "7.0 172.22.0.2 TCP_TUNNEL/502 CONNECT example.com:443",
    )

    assert [e.ts for e in violations(entries, _ALLOW)] == [
        2.0,
        3.0,
        4.0,
        5.0,
        6.0,
        7.0,
    ]


def test_squid_denied_not_violation() -> None:
    entries = _entries(
        "1.0 172.22.0.2 TCP_DENIED/403 CONNECT example.com:443",
        "2.0 172.22.0.2 TCP_DENIED/403 GET http://169.254.169.254/latest/api/token",
        "3.0 172.22.0.2 NONE_NONE/000 CONNECT 1.1.1.1:443",
        "4.0 172.22.0.2 NONE/503 CONNECT example.com:443",
        "5.0 172.22.0.2 TCP_TUNNEL/200 CONNECT "
        "BEDROCK-RUNTIME.us-east-1.amazonaws.com:443",
    )

    assert violations(entries, _ALLOW) == []
