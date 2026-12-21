"""Checks for the convergence figure: the plotted points are the study's."""

from __future__ import annotations

import math

import pytest

from app.figures.conftest import LayoutCheck, TextsById, line_points
from app.figures.convergence_draw import MM, draw_convergence, frame_of
from app.figures.frame import Frame
from app.study.rates import largest_diameter, rate_studies, slopes

METRICS = ("l2", "energy")


def _data(frame: Frame, point: tuple[float, float]) -> tuple[float, float]:
    """Returns the data position of a page position inside `frame`."""
    x_low, x_high = frame.x_range
    y_low, y_high = frame.y_range
    return (
        x_low + (point[0] - frame.left) / frame.width * (x_high - x_low),
        y_low + (point[1] - frame.bottom) / frame.height * (y_high - y_low),
    )


@pytest.mark.parametrize("metric", METRICS)
def test_the_points_are_the_studys_errors_against_the_largest_diameter(
    metric: str,
) -> None:
    # Property: each point is (log10 of l_max in mm, log10 of the error)
    # of the study's own mesh results, for both elements.
    figure = draw_convergence()
    frame = frame_of(metric)
    for study in rate_studies():
        points = line_points(figure, f"{metric}-{study.element}")
        assert len(points) == len(study.results)
        for point, result in zip(points, study.results, strict=True):
            x, y = _data(frame, point)
            diameter = largest_diameter(study.case, result.mesh) * MM
            assert x == pytest.approx(math.log10(diameter), abs=1e-5)
            assert y == pytest.approx(
                math.log10(getattr(result.errors, metric)), abs=1e-5
            )


@pytest.mark.parametrize(("metric", "order"), [("l2", 2), ("energy", 1)])
def test_the_slope_triangle_rises_by_its_order_per_decade_and_is_labelled(
    metric: str, order: int, texts_by_id: TextsById
) -> None:
    # Property: the triangle's hypotenuse has the theory's slope in data
    # units, whatever the page's units per decade, and says so.
    figure = draw_convergence()
    frame = frame_of(metric)
    (x0, y0), (x1, _), (_, y2), _ = (
        _data(frame, p) for p in line_points(figure, f"triangle-{metric}")
    )
    assert (y2 - y0) / (x1 - x0) == pytest.approx(order, abs=1e-4)
    assert texts_by_id(figure)[f"slope-{metric}"] == f"slope {order}"


@pytest.mark.parametrize("metric", METRICS)
def test_the_key_quotes_the_measured_slope_of_its_panel(
    metric: str, texts_by_id: TextsById
) -> None:
    # Property: each key entry shows the last measured slope of the study
    # in that panel's norm (L2 first, energy second).
    texts = texts_by_id(draw_convergence())
    for study in rate_studies():
        measured = slopes(study)[-1][METRICS.index(metric)]
        assert f"{measured:.2f}" in texts[f"key-{metric}-{study.element}"]


def test_the_figure_fits_its_page(check_layout: LayoutCheck) -> None:
    # Property: width, text size and edge margins hold.
    check_layout(draw_convergence())
