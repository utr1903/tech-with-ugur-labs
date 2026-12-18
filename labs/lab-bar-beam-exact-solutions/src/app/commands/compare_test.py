"""Tests for the compare command."""

from __future__ import annotations

import pytest

from app.commands import compare as compare_command
from app.commands.invoke import Invoke
from app.compare.slenderness import RatioRow
from app.settings import Settings


def test_compare_prints_three_tables(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0, the worked ratios, the 0.375 limit and computed agreement lines.
    assert invoke(settings, "compare") == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert any(line.split() == ["10", "1.0078", "1.0078"] for line in lines)
    assert any(line.split() == ["2", "1.1950", "1.1950"] for line in lines)
    assert any(line.split()[:1] == ["100"] and "0.3750" in line for line in lines)
    assert "beam-simple-uniform: V and M agree in both theories" in lines
    assert "beam-propped-uniform: V and M differ in the two theories" in lines


def test_a_wrong_closed_form_fails_the_command(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
    invoke: Invoke,
) -> None:
    # Property: a solved ratio that disagrees with the closed form gives exit 1.
    monkeypatch.setattr(
        compare_command,
        "ratio_rows",
        lambda **_kwargs: (RatioRow(10, 1.0078, 1.5), RatioRow(100, 1.0, 1.0)),
    )
    assert invoke(settings, "compare") == 1
    assert "closed form" in capsys.readouterr().out
