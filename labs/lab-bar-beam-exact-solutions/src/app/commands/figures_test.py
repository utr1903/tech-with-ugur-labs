"""Checks for `app figures`, which draws the README's figures."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.figures.catalogue import FIGURE_FILES
from app.settings import Settings

FIGURES_HEADING = (
    "Figures of the derivation, the ten load cases and the two beam theories"
)


def test_the_command_writes_every_figure_and_names_it(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0, one heading, then one `figure <path>` line per file,
    # in the catalogue's order, and each file is an SVG.
    assert invoke(settings, "figures") == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == FIGURES_HEADING
    assert len(out) == 1 + len(FIGURE_FILES) == 16
    for name, line in zip(FIGURE_FILES, out[1:], strict=True):
        assert line.split() == ["figure", str(settings.output_dir / name)]
        assert (settings.output_dir / name).read_bytes().startswith(b"<?xml")


def test_a_second_run_writes_the_same_bytes(settings: Settings, invoke: Invoke) -> None:
    # Property: redrawing changes nothing, so images/ can be compared to it.
    assert invoke(settings, "figures") == 0
    first = {n: (settings.output_dir / n).read_bytes() for n in FIGURE_FILES}
    assert invoke(settings, "figures") == 0
    assert {n: (settings.output_dir / n).read_bytes() for n in FIGURE_FILES} == first
