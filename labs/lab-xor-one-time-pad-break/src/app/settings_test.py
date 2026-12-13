"""Checks for environment-driven settings."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import SettingsError
from app.settings import load_settings

_VARIABLES = (
    "KEYS_DIR",
    "CAPTURE_DIR",
    "DISK_DIR",
    "FINDINGS_DIR",
    "OUTPUT_DIR",
    "SAMPLE_DIR",
    "SAMPLE_ADDITION_DIR",
    "STATISTICS_FILE",
    "MESSAGES_FILE",
    "BOB_HOST",
    "BOB_PORT",
    "WIRE_HOST",
    "WIRE_PORT",
)


def test_defaults_apply_when_environment_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: with no variables set, the container paths are used.
    for name in _VARIABLES:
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


def test_non_integer_port_names_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    # Property: a bad port raises SettingsError naming the variable and value.
    monkeypatch.setenv("BOB_PORT", "nine")
    with pytest.raises(SettingsError, match="BOB_PORT.*'nine'"):
        load_settings()
