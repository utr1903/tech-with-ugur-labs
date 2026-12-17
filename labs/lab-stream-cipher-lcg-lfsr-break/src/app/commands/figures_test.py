"""Checks for `app figures`, which draws the README's figures."""

from __future__ import annotations

import pytest

from app.commands.figures import FIGURE_FILES
from app.commands.invoke import Invoke
from app.settings import Settings


def test_the_command_writes_three_figures_and_names_the_examples(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: the three SVG files, and lines that say what they draw.
    assert invoke(settings, "figures") == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:3] == [
        "Figures of the hand examples, drawn by the lab's own generators",
        "  LCG         alpha = 5, beta = 3, mu = 16, rho_0 = 7",
        "  LFSR        L = 4, T(X) = 1 + X^3 + X^4, sigma_0..sigma_3 = 1 0 1 1",
    ]
    assert FIGURE_FILES == ("lcg-words.svg", "lfsr-steps.svg", "lfsr-xor.svg")
    for name, line in zip(FIGURE_FILES, out[3:], strict=True):
        assert line == f"  figure      {settings.output_dir / name}"
        assert (settings.output_dir / name).read_bytes().startswith(b"<?xml")


def test_a_second_run_writes_the_same_bytes(settings: Settings, invoke: Invoke) -> None:
    # Property: redrawing changes nothing, so images/ can be compared to it.
    assert invoke(settings, "figures") == 0
    first = {n: (settings.output_dir / n).read_bytes() for n in FIGURE_FILES}
    assert invoke(settings, "figures") == 0
    assert {n: (settings.output_dir / n).read_bytes() for n in FIGURE_FILES} == first
