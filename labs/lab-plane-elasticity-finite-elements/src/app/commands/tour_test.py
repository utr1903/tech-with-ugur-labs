"""Tests for the tour command."""

from __future__ import annotations

import pytest

from app.cases import CASE_NAMES
from app.commands.invoke import Invoke
from app.settings import Settings


def test_tour_shows_every_case_on_both_elements(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: per case and element, three node lines and that case's checks.
    assert invoke(settings, "tour") == 0
    out = capsys.readouterr().out
    for case in CASE_NAMES:
        for element in ("q4", "t3"):
            assert f"{case}, {element}:" in out
            assert f"solver: {case}, {element}," in out
    assert out.count("  node ") == 3 * 2 * len(CASE_NAMES)
    assert "notations: patch, t3" in out
    assert "equilibrium: cantilever-end-moment, q4, 20x2" in out
    assert "link: part 1 beam" in out
    assert "does not hold" not in out
