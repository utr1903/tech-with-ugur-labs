"""Tests for the tour command."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings


def test_tour_shows_all_sixteen_solutions(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: sixteen headings, headline results, no blanket verdicts.
    assert invoke(settings, "tour") == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    rules = [i for i, line in enumerate(lines) if line and set(line) == {"-"}]
    assert len(rules) == 16
    assert "Cantilever, tip force (euler-bernoulli)" in lines
    # drawn with the pretty printer of `derive`: reactions as R(0) and M(0)
    assert "  w(L) = " in out
    assert "  R(0) = P" in lines
    assert "  M(0) = -L⋅P" in lines
    # a Timoshenko headline reads bending plus shear
    assert any("κGA" in line for line in lines)
    assert "**" not in out
    assert "make derive" in lines[-3]
    assert "make check" in lines[-2]
    assert "make compare" in lines[-2]
    assert "passed" not in out
