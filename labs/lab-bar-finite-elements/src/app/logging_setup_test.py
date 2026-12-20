"""Checks for the logging setup: the level comes from LOG_LEVEL."""

from __future__ import annotations

import pytest

from app.errors import SettingsError
from app.logging_setup import configure_logging


def test_an_unknown_level_is_a_settings_error(monkeypatch: pytest.MonkeyPatch) -> None:
    # Property: LOG_LEVEL=verbose fails with the valid levels named, not a KeyError.
    monkeypatch.setenv("LOG_LEVEL", "verbose")
    with pytest.raises(SettingsError, match="'verbose'.*critical, error, warning"):
        configure_logging(app_name="test")


def test_a_known_level_in_any_case_is_accepted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: the level name is read without regard to case.
    monkeypatch.setenv("LOG_LEVEL", "Warning")
    configure_logging(app_name="test")
