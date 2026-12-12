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
