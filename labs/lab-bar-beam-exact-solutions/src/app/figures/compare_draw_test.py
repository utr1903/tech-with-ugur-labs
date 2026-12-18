"""Checks the two figures that set the beam theories side by side."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from app.compare.slenderness import SWEEP, closed_form_ratio, ratio_rows
from app.figures.compare_draw import draw_ratio, draw_short_slender
from app.figures.conftest import LayoutCheck, TextsById
from app.logging_setup import Logger
from app.reference.section import REFERENCE


def _closed_form(slenderness: float) -> float:
    """1 + (1 + nu) / (2 kappa) (h / L)^2 of the reference section."""
    return closed_form_ratio(
        slenderness, poisson=REFERENCE.poisson, shear_factor=REFERENCE.shear_factor
    )


def _line(figure: Figure, gid: str) -> tuple[list[float], list[float]]:
    """The x and y data of the line `gid`."""
    for line in figure.findobj(Line2D):
        if line.get_gid() == gid:
            xs = np.asarray(line.get_xdata(), dtype=float).tolist()
            ys = np.asarray(line.get_ydata(), dtype=float).tolist()
            return [float(x) for x in xs], [float(y) for y in ys]
    raise AssertionError(f"no line {gid}")


def test_short_and_slender_cantilevers_each_show_both_theories() -> None:
    # Property: four curves of w / w_EB(L) over x / L; Euler-Bernoulli ends
    # at 1, Timoshenko at the closed-form ratio; deflection drawn down.
    figure = draw_short_slender()
    curves = [
        ln for ln in figure.findobj(Line2D) if str(ln.get_gid()).startswith("curve-")
    ]
    assert len(curves) == 4
    for slenderness in (2, 10):
        xs, euler = _line(figure, f"curve-{slenderness}-EB")
        _, timoshenko = _line(figure, f"curve-{slenderness}-T")
        assert xs[0] == 0 and xs[-1] == 1
        assert euler[0] == 0 and euler[-1] == pytest.approx(1, rel=1e-9)
        # Both deflections are rounded to 9 digits, so their ratio to ~1e-9.
        assert timoshenko[-1] == pytest.approx(_closed_form(slenderness), rel=1e-8)
    assert all(axis.yaxis_inverted() for axis in figure.axes)


def test_the_ratio_markers_are_the_solved_rows(log: Logger) -> None:
    # Property: the markers are ratio_rows' solved values at the sweep's
    # L/h, the line is the closed form, and L/h is on a log axis.
    figure = draw_ratio()
    xs, ys = _line(figure, "solved")
    rows = ratio_rows(log=log)
    assert xs == [float(s) for s in SWEEP]
    # The markers divide two values rounded to 9 digits: equal to ~1e-9.
    assert ys == pytest.approx([r.solved for r in rows], rel=1e-8)
    line_xs, line_ys = _line(figure, "closed-form")
    assert line_xs[0] == SWEEP[0] and line_xs[-1] == SWEEP[-1]
    assert line_ys == pytest.approx([_closed_form(s) for s in line_xs], rel=1e-12)
    assert figure.axes[0].get_xscale() == "log"


def test_the_worked_points_are_annotated(texts_by_id: TextsById) -> None:
    # Property: L/h = 2 gives 1.195 and L/h = 10 gives 1.008.
    found = texts_by_id(draw_ratio())
    assert found["worked-2"].endswith("1.195")
    assert found["worked-10"].endswith("1.008")


@pytest.mark.parametrize("draw", [draw_short_slender, draw_ratio])
def test_the_comparisons_fit_a_column_and_keep_their_margins(
    draw: Callable[[], Figure], check_layout: LayoutCheck
) -> None:
    # Property: at most 8 inches wide, no text under 10 pt, and every
    # curve, marker line and shape clear of its axes' frame.
    check_layout(draw())
