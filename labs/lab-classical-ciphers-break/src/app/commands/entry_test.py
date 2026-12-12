"""Checks for the entrypoint's failure mapping."""

from __future__ import annotations

import argparse

import pytest

from app.commands import keys
from app.commands.invoke import Invoke
from app.errors import CipherError
from app.settings import Settings


def test_lab_error_becomes_reader_line_and_exit_code(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
) -> None:
    # Property: a LabError yields exit code 1 and one line, no traceback.
    def failing(_args: argparse.Namespace, **_kwargs: object) -> None:
        """Stands in for a command that fails with a LabError."""
        raise CipherError("bad key")

    monkeypatch.setattr(keys, "run", failing)
    assert invoke(settings, "keys", "--seed", "1") == 1
    out = capsys.readouterr().out
    assert out == "The command 'keys' failed: bad key\n"
    assert "Traceback (most recent call last)" not in out


def test_unexpected_error_still_prints_one_reader_line(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
) -> None:
    # Property: any other exception also yields exit code 1 and one line.
    def failing(_args: argparse.Namespace, **_kwargs: object) -> None:
        """Stands in for a command that hits an error the lab did not foresee."""
        raise ValueError("name is too long")

    monkeypatch.setattr(keys, "run", failing)
    assert invoke(settings, "keys", "--seed", "1") == 1
    out = capsys.readouterr().out
    assert out == (
        "The command 'keys' failed unexpectedly (ValueError: name is too long). "
        "Rerun with LOG_LEVEL=info to see the log.\n"
    )


def test_interrupt_is_not_turned_into_a_reader_line(
    monkeypatch: pytest.MonkeyPatch, settings: Settings, invoke: Invoke
) -> None:
    # Property: Ctrl-C and exits are not errors, so they pass through untouched.
    def interrupted(_args: argparse.Namespace, **_kwargs: object) -> None:
        """Stands in for a command the reader stops with Ctrl-C."""
        raise KeyboardInterrupt

    monkeypatch.setattr(keys, "run", interrupted)
    with pytest.raises(KeyboardInterrupt):
        invoke(settings, "keys", "--seed", "1")
