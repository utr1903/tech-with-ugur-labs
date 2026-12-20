"""Tests for the tour command."""

from __future__ import annotations

import pytest

from app.cases import CASES
from app.commands.invoke import Invoke
from app.settings import Settings


def test_tour_shows_every_case_at_two_meshes(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: per case, both meshes with u_h, reactions and check lines.
    assert invoke(settings, "tour") == 0
    out = capsys.readouterr().out
    for case in CASES.values():
        assert case.title in out
    assert out.count("4 linear elements") == len(CASES)
    assert out.count("2 quadratic elements") == len(CASES)
    assert out.count("against the key [mm]:") == 2 * len(CASES)
    assert out.count("reactions, against the key [kN]:") == 2 * len(CASES)
    assert "reactions: bar-fixed-fixed-ramp, p=2, 2 elements:" in out
    assert "solver: bar-tip-force, p=1, 2 elements: largest |K 1| / max|K|" in out
    assert "does not hold" not in out
