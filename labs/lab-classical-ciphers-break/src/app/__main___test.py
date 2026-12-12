"""Checks for the entrypoint's failure mapping."""

from __future__ import annotations

import sys

import pytest

from app import __main__ as entry
from app.errors import CipherError
from app.logging_setup import Logger


def test_lab_error_becomes_reader_line_and_exit_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a LabError yields exit code 1 and one line, no traceback.
    def failing(_log: Logger) -> None:
        raise CipherError("bad key")

    monkeypatch.setitem(entry.COMMANDS, "demo", failing)
    monkeypatch.setattr(sys, "argv", ["app", "demo"])
    assert entry.main() == 1
    out = capsys.readouterr().out
    assert "The command 'demo' failed: bad key" in out
    assert "Traceback (most recent call last)" not in out
