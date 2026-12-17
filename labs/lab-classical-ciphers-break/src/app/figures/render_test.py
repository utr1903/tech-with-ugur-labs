"""Checks every figure can be written: its text and maths all render."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from matplotlib.figure import Figure

from app.figures.catalogue import FIGURE_FILES, FIGURES
from app.figures.svg import write_svg
from app.logging_setup import Logger


def test_every_file_is_an_svg_named_once() -> None:
    # Property: the catalogue names each figure once, as an SVG file.
    assert len(set(FIGURE_FILES)) == len(FIGURE_FILES)
    assert all(name.endswith(".svg") for name in FIGURE_FILES)


@pytest.mark.parametrize(("name", "draw"), FIGURES)
def test_the_figure_writes_and_every_text_stays_inside(
    name: str, draw: Callable[[], Figure], tmp_path: Path, log: Logger
) -> None:
    # Property: the file is written (all maths parses) and no text runs off
    # any edge of the figure.
    figure = draw()
    write_svg(figure, tmp_path / name, log=log)
    figure.draw_without_rendering()
    width, height = figure.bbox.width, figure.bbox.height
    for text in figure.axes[0].texts:
        box = text.get_window_extent()
        assert box.x0 >= 0 and box.x1 <= width, text.get_text()
        assert box.y0 >= 0 and box.y1 <= height, text.get_text()
