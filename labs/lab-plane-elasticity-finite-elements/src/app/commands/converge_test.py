"""Tests for the converge and locking commands (the full runs happen in `make`)."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings


def test_locking_command_prints_the_table(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: one row per element count, columns r, n_x, Q4, predicted, T3.
    assert invoke(settings, "locking") == 0
    out = capsys.readouterr().out
    for text in ("zeta Q4", "zeta predicted", "zeta T3", "80", "difference"):
        assert text in out
