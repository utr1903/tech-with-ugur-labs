"""Checks every figure can be written: its text and maths all render."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from matplotlib.figure import Figure
from matplotlib.text import Text

from app.cases.catalogue import CASES
from app.figures.catalogue import FIGURE_FILES, FIGURES
from app.figures.parts import TEXT_FONT
from app.figures.svg import write_svg
from app.logging_setup import Logger


def test_every_file_is_an_svg_named_once() -> None:
    # Property: the catalogue names each figure once, as an SVG file.
    assert len(set(FIGURE_FILES)) == len(FIGURE_FILES)
    assert all(name.endswith(".svg") for name in FIGURE_FILES)


def test_the_derivation_figures_are_catalogued() -> None:
    # Property: the three sign-convention figures are among the files.
    assert {"bar-slice.svg", "beam-slice.svg", "beam-kinematics.svg"} <= set(
        FIGURE_FILES
    )


def test_every_case_and_both_comparisons_are_catalogued() -> None:
    # Property: 15 files: 3 derivation figures, one per load case, and the
    # two comparisons of the theories.
    assert len(FIGURE_FILES) == 15
    assert {f"{case.name}.svg" for case in CASES} <= set(FIGURE_FILES)
    assert {"theories-short-slender.svg", "deflection-ratio.svg"} <= set(FIGURE_FILES)


@pytest.mark.parametrize(("name", "draw"), FIGURES)
def test_every_text_names_its_font(name: str, draw: Callable[[], Figure]) -> None:
    # Property: every visible text, tick labels and legends included, is
    # set in the named font, so no default can swap the glyphs.
    figure = draw()
    figure.draw_without_rendering()
    texts = [t for t in figure.findobj(Text) if t.get_text() and t.get_visible()]
    assert texts, name
    for text in texts:
        assert text.get_fontfamily() == [TEXT_FONT], (name, text.get_text())


@pytest.mark.parametrize(("name", "draw"), FIGURES)
def test_the_figure_writes_and_every_text_stays_inside(
    name: str, draw: Callable[[], Figure], tmp_path: Path, log: Logger
) -> None:
    # Property: the file is written (all maths parses) and no text of any
    # axis runs off any edge of the figure.
    figure = draw()
    write_svg(figure, tmp_path / name, log=log)
    figure.draw_without_rendering()
    width, height = figure.bbox.width, figure.bbox.height
    for text in (t for axis in figure.axes for t in axis.texts):
        box = text.get_window_extent()
        assert box.x0 >= 0 and box.x1 <= width, text.get_text()
        assert box.y0 >= 0 and box.y1 <= height, text.get_text()


@pytest.mark.parametrize(("name", "draw"), FIGURES)
def test_two_writes_of_the_figure_give_the_same_bytes(
    name: str, draw: Callable[[], Figure], tmp_path: Path, log: Logger
) -> None:
    # Property: drawing and writing a figure twice gives identical files.
    write_svg(draw(), tmp_path / "a" / name, log=log)
    write_svg(draw(), tmp_path / "b" / name, log=log)
    assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
