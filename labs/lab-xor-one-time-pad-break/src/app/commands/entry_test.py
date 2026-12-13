"""Checks for the entrypoint's failure mapping."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from types import ModuleType

import pytest

from app import __main__ as entry
from app.commands.invoke import Invoke
from app.commands.render import Subparsers
from app.errors import CipherError
from app.settings import Settings

# What a command's `run` looks like to the entrypoint.
type Run = Callable[..., None]


def _install(monkeypatch: pytest.MonkeyPatch, run: Run) -> None:
    """Makes `app demo` the only command, running `run`."""

    def register(subparsers: Subparsers) -> None:
        """Adds `app demo`, the stand-in command, to the parser."""
        subparsers.add_parser("demo").set_defaults(run=run)

    # A real module object, shaped like every command module.
    module = ModuleType("demo")
    module.__dict__["register"] = register
    monkeypatch.setattr(entry, "COMMAND_MODULES", (module,))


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

    _install(monkeypatch, failing)
    assert invoke(settings, "demo") == 1
    out = capsys.readouterr().out
    assert out == "The command 'demo' failed: bad key\n"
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

    _install(monkeypatch, failing)
    assert invoke(settings, "demo") == 1
    out = capsys.readouterr().out
    assert out == (
        "The command 'demo' failed unexpectedly (ValueError: name is too long). "
        "Rerun with LOG_LEVEL=info to see the log.\n"
    )


def test_interrupt_is_not_turned_into_a_reader_line(
    monkeypatch: pytest.MonkeyPatch, settings: Settings, invoke: Invoke
) -> None:
    # Property: Ctrl-C and exits are not errors, so they pass through untouched.
    def interrupted(_args: argparse.Namespace, **_kwargs: object) -> None:
        """Stands in for a command the reader stops with Ctrl-C."""
        raise KeyboardInterrupt

    _install(monkeypatch, interrupted)
    with pytest.raises(KeyboardInterrupt):
        invoke(settings, "demo")


def test_a_command_that_succeeds_exits_zero(
    monkeypatch: pytest.MonkeyPatch, settings: Settings, invoke: Invoke
) -> None:
    # Property: a command that returns normally yields exit code 0.
    def quiet(_args: argparse.Namespace, **_kwargs: object) -> None:
        """Stands in for a command that does its work and returns."""

    _install(monkeypatch, quiet)
    assert invoke(settings, "demo") == 0
