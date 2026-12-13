"""Checks for `app theory`, the exact counting step."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings


def test_the_command_prints_the_five_sections_in_order(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: five numbered headings, in order, and exit code 0.
    assert invoke(settings, "theory") == 0
    out = capsys.readouterr().out
    headings = [
        line for line in out.splitlines() if line[:2] in {"1.", "2.", "3.", "4.", "5."}
    ]
    assert [h[:2] for h in headings] == ["1.", "2.", "3.", "4.", "5."]
    assert "changes from run to run" in out
