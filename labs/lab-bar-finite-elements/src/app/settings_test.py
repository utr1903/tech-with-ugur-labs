"""Checks for environment-driven settings."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.settings import load_settings


def test_default_applies_when_environment_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: with no variable set, the container path is used.
    monkeypatch.delenv("OUTPUT_DIR", raising=False)
    assert load_settings().output_dir == Path("/app/output")


def test_environment_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    # Property: a set variable wins over the default.
    monkeypatch.setenv("OUTPUT_DIR", "/tmp/out")
    assert load_settings().output_dir == Path("/tmp/out")
