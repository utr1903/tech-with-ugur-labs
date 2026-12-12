"""Checks for environment-driven settings."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.settings import load_settings


def test_defaults_apply_when_environment_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: with no variables set, the container paths are used.
    for name in ("KEYS_DIR", "BOB_PORT", "MESSAGES_FILE", "WIRE_HOST"):
        monkeypatch.delenv(name, raising=False)
    settings = load_settings()
    assert settings.keys_dir == Path("/app/keys")
    assert settings.bob_port == 9000
    assert settings.wire_host == "wire"


def test_environment_overrides_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    # Property: a set variable wins, and ports are parsed as integers.
    monkeypatch.setenv("KEYS_DIR", "/tmp/k")
    monkeypatch.setenv("WIRE_PORT", "1234")
    settings = load_settings()
    assert settings.keys_dir == Path("/tmp/k")
    assert settings.wire_port == 1234
