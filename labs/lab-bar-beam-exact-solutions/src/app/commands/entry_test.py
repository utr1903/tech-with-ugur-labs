"""Checks for the entrypoint and the command table."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings


def test_cases_command_succeeds(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: the cases command exits 0 and prints a line for the reader.
    assert invoke(settings, "cases") == 0
    assert capsys.readouterr().out != ""


def test_unknown_command_exits_with_usage_error(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: argparse rejects an unknown command with exit status 2.
    with pytest.raises(SystemExit) as raised:
        invoke(settings, "no-such-command")
    assert raised.value.code == 2
