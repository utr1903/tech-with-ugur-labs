from __future__ import annotations

from app.commands.serve import resolve


def test_resolve_returns_unique_address_strings() -> None:
    addrs = resolve("127.0.0.1", 80)

    assert addrs == ("127.0.0.1",)
