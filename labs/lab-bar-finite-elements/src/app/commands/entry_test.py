"""Checks for the entrypoint and the command table."""

from __future__ import annotations

import sys

import pytest

from app import __main__ as entry
from app.commands.invoke import Invoke
from app.settings import Settings


def test_unknown_command_exits_with_usage_error(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: argparse rejects an unknown command with exit status 2.
    with pytest.raises(SystemExit) as raised:
        invoke(settings, "no-such-command")
    assert raised.value.code == 2


def test_an_unknown_log_level_is_one_plain_line(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
) -> None:
    # Property: LOG_LEVEL=verbose exits 1 with one line naming the valid levels.
    monkeypatch.setenv("OUTPUT_DIR", str(settings.output_dir))
    monkeypatch.setenv("LOG_LEVEL", "verbose")
    monkeypatch.setattr(sys, "argv", ["app", "no-such-command"])
    assert entry.main() == 1
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 1
    assert "LOG_LEVEL" in out[0]
    assert "critical, error, warning, info, debug" in out[0]
