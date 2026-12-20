"""Tests for the converge command."""

from __future__ import annotations

import pytest

from app.cases import CASE_NAMES
from app.commands.invoke import Invoke
from app.settings import Settings


def test_converge_prints_the_measured_rates(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: every case is named, slopes come beside the theory, and
    # contained studies say u is in the element space.
    assert invoke(settings, "converge") == 0
    out = capsys.readouterr().out
    for name in CASE_NAMES:
        assert name in out
    assert "slope of the energy error, 32 → 64 elements: 1.000 (theory 1)" in out
    assert "slope of the L2 error, 32 → 64 elements: 3.000 (theory 3)" in out
    assert "Errors are relative: each is divided by the same norm of u" in out
    assert "u is in the element space: largest relative error" in out
