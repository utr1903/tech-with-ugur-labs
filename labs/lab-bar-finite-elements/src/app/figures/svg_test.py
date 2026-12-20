"""Checks for writing the figures as SVG files that never change."""

from __future__ import annotations

from pathlib import Path

from matplotlib.figure import Figure

from app.figures.svg import new_figure, write_svg
from app.logging_setup import Logger


def _sample() -> Figure:
    """Returns a small figure with one line of text on it."""
    figure = new_figure(2, 1)
    figure.text(0.5, 0.5, "$N + \\mathrm{d}N$")
    return figure


def test_the_same_figure_writes_the_same_bytes(tmp_path: Path, log: Logger) -> None:
    # Property: two drawings of one input are identical, byte for byte.
    for name in ("a", "b"):
        write_svg(_sample(), tmp_path / name / "x.svg", log=log)
    first = (tmp_path / "a" / "x.svg").read_bytes()
    assert first == (tmp_path / "b" / "x.svg").read_bytes()


def test_the_svg_carries_no_date(tmp_path: Path, log: Logger) -> None:
    # Property: nothing in the file records when it was drawn.
    write_svg(_sample(), tmp_path / "x.svg", log=log)
    assert b"<dc:date>" not in (tmp_path / "x.svg").read_bytes()


def test_the_background_is_opaque_white(tmp_path: Path, log: Logger) -> None:
    # Property: on a dark page the figure keeps its white ground.
    write_svg(_sample(), tmp_path / "x.svg", log=log)
    assert b"fill: #ffffff" in (tmp_path / "x.svg").read_bytes()


def test_no_temporary_file_is_left(tmp_path: Path, log: Logger) -> None:
    # Property: only the finished file remains in the folder.
    write_svg(_sample(), tmp_path / "x.svg", log=log)
    assert [p.name for p in tmp_path.iterdir()] == ["x.svg"]
