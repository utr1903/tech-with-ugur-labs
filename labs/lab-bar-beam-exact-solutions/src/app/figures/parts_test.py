"""Checks for the pieces the figures are built from."""

from __future__ import annotations

import pytest
from matplotlib.text import Text

from app.figures.conftest import LayoutCheck, arrow_ends, text_position, turning
from app.figures.parts import (
    MATH_FONTS,
    TEXT_FONT,
    arrow,
    canvas,
    curved_arrow,
    dimension,
    label,
)


def test_the_canvas_keeps_units_square() -> None:
    # Property: one unit across is as long as one unit up.
    figure, axis = canvas(6, 12, 4)
    assert figure.get_figheight() == pytest.approx(2.0)
    assert axis.get_xlim() == (0, 12) and axis.get_ylim() == (0, 4)


def test_a_label_names_its_fonts() -> None:
    # Property: every label carries its text and maths font, so no default
    # can swap the glyphs.
    figure, axis = canvas(4, 8, 4)
    label(axis, 1, 1, "$N$", gid="n")
    (text,) = [t for t in figure.findobj(Text) if t.get_gid() == "n"]
    assert text.get_fontfamily() == [TEXT_FONT]
    assert text.get_fontproperties().get_math_fontfamily() == MATH_FONTS


def test_an_arrow_runs_from_start_to_end() -> None:
    # Property: the head sits at `end`, the tail at `start`.
    figure, axis = canvas(4, 8, 4)
    arrow(axis, (1, 2), (3, 2), gid="a")
    tail, tip = arrow_ends(figure, "a")
    assert tail == pytest.approx((1, 2)) and tip == pytest.approx((3, 2), abs=0.05)


def test_a_curved_arrow_turns_the_way_its_angles_run() -> None:
    # Property: increasing angles turn counter-clockwise on the page,
    # decreasing angles clockwise.
    figure, axis = canvas(4, 8, 4)
    curved_arrow(axis, (4, 2), 1, -40, 40, gid="ccw")
    curved_arrow(axis, (4, 2), 1, 220, 140, gid="cw")
    assert turning(figure, "ccw", (4, 2)) > 0
    assert turning(figure, "cw", (4, 2)) < 0
    _, tip = arrow_ends(figure, "ccw")
    assert tip[1] > 2  # the head ends above the centre, at 40 degrees


def test_a_dimension_writes_its_text_between_the_ends() -> None:
    # Property: the length label sits halfway along the dimension line.
    figure, axis = canvas(4, 8, 4)
    dimension(axis, (1, 1), (5, 1), r"$\mathrm{d}x$", gid="dx")
    x, _ = text_position(figure, "dx")
    assert x == pytest.approx(3)


def test_the_layout_check_sees_lines_and_every_axis(check_layout: LayoutCheck) -> None:
    # Property: a line on an edge, or a shape at the edge of a second
    # panel, fails the layout check as a shape in the first panel would.
    figure, axis = canvas(4, 8, 4)
    label(axis, 4, 2, "$x$")
    check_layout(figure)
    axis.plot([0.0, 4.0], [2.0, 2.0])
    with pytest.raises(AssertionError):
        check_layout(figure)
    figure, axis = canvas(4, 8, 4)
    label(axis, 4, 2, "$x$")
    lower = figure.add_axes((0.0, 0.0, 1.0, 0.5))
    lower.set_xlim(0, 8)
    lower.set_ylim(0, 2)
    arrow(lower, (1, 0.05), (3, 0.05))
    with pytest.raises(AssertionError):
        check_layout(figure)
