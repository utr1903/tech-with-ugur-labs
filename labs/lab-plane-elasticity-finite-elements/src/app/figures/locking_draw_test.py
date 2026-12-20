"""Checks for the locking figure: the plotted points are the table's."""

from __future__ import annotations

import math

import pytest

from app.figures.conftest import LayoutCheck, line_points
from app.figures.locking_draw import draw_locking, frame_of
from app.logging_setup import get_logger
from app.study.locking import locking_table, predicted_ratio


def _data(point: tuple[float, float]) -> tuple[float, float]:
    """Returns (log10 r, zeta) of a page position."""
    frame = frame_of()
    x_low, x_high = frame.x_range
    y_low, y_high = frame.y_range
    return (
        x_low + (point[0] - frame.left) / frame.width * (x_high - x_low),
        y_low + (point[1] - frame.bottom) / frame.height * (y_high - y_low),
    )


@pytest.mark.parametrize("element", ["q4", "t3"])
def test_the_points_are_the_tables_measurements(element: str) -> None:
    # Property: one point per row at (log10 r, measured zeta).
    rows = locking_table(log=get_logger())
    points = line_points(draw_locking(), f"measured-{element}")
    assert len(points) == len(rows)
    for point, row in zip(points, rows, strict=True):
        x, y = _data(point)
        assert x == pytest.approx(math.log10(row.ratio), abs=1e-5)
        assert y == pytest.approx(getattr(row, element), abs=1e-5)


def test_the_curve_is_the_prediction_and_the_q4_points_lie_on_it() -> None:
    # Property: every curve point is zeta = predicted(r) at its r, and
    # each Q4 measurement sits on that curve to plotting precision.
    figure = draw_locking()
    for point in line_points(figure, "predicted"):
        x, y = _data(point)
        assert y == pytest.approx(predicted_ratio(10**x), abs=1e-5)
    for point in line_points(figure, "measured-q4"):
        x, y = _data(point)
        assert y == pytest.approx(predicted_ratio(10**x), abs=1e-5)


def test_the_figure_fits_its_page(check_layout: LayoutCheck) -> None:
    # Property: width, text size and edge margins hold.
    check_layout(draw_locking())
