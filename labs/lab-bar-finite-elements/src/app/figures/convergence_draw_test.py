"""Checks for the convergence figures: the study's errors, slope triangles."""

from __future__ import annotations

import math

import pytest

from app.figures.conftest import LayoutCheck, TextsById, line_points
from app.figures.convergence_draw import (
    METRICS,
    draw_convergence,
    frame_for,
    plotted,
)
from app.study.converge import studies


@pytest.mark.parametrize(("metric", "offset"), [("l2", 1), ("energy", 0)])
def test_each_triangle_names_its_degree_and_slope(
    metric: str, offset: int, texts_by_id: TextsById
) -> None:
    # Property: each triangle's label reads "p = <degree>: slope <rise>".
    texts = texts_by_id(draw_convergence(metric))
    for p in (1, 2):
        assert texts[f"slope-{p}"] == f"$p = {p}$: slope ${p + offset}$"


@pytest.mark.parametrize("metric", METRICS)
def test_exactly_the_open_studies_are_plotted(metric: str) -> None:
    # Property: studies whose u is in the element space (rounding only)
    # are left out; the five that really converge remain, in order.
    assert [(s.case.name, s.order) for s in plotted()] == [
        ("bar-own-weight", 1),
        ("bar-fixed-fixed-ramp", 1),
        ("bar-fixed-fixed-ramp", 2),
        ("bar-taper-tip-force", 1),
        ("bar-taper-tip-force", 2),
    ]
    figure = draw_convergence(metric)
    for study in plotted():
        line_points(figure, f"error-{study.case.name}-p{study.order}")


@pytest.mark.parametrize("metric", METRICS)
def test_the_plotted_errors_are_the_studys(metric: str) -> None:
    # Property: every point is (l_e / L, relative error) of its mesh.
    frame = frame_for(metric)
    figure = draw_convergence(metric)
    for study in plotted():
        points = line_points(figure, f"error-{study.case.name}-p{study.order}")
        assert len(points) == len(study.results)
        for (px, py), result in zip(points, study.results, strict=True):
            error = getattr(result.errors, metric)
            assert px == pytest.approx(
                frame.px(math.log10(1 / result.elements)), abs=1e-5
            )
            assert py == pytest.approx(frame.py(math.log10(error)), abs=1e-5)


@pytest.mark.parametrize(("metric", "offset"), [("l2", 1), ("energy", 0)])
def test_each_triangle_has_the_theoretical_slope(metric: str, offset: int) -> None:
    # Property: L2 triangles rise p + 1 decades per decade, energy ones p.
    frame = frame_for(metric)
    figure = draw_convergence(metric)
    for p in (1, 2):
        corners = line_points(figure, f"triangle-{p}")
        (x0, y0), (x1, _), (_, y2) = corners[0], corners[1], corners[2]
        run = (x1 - x0) / frame.width * (frame.x_range[1] - frame.x_range[0])
        rise = (y2 - y0) / frame.height * (frame.y_range[1] - frame.y_range[0])
        assert rise / run == pytest.approx(p + offset, abs=1e-4)


@pytest.mark.parametrize("metric", METRICS)
def test_the_triangles_follow_the_measured_rates(metric: str) -> None:
    # Property: the last measured slope of each plotted study is within
    # 0.05 of the triangle it sits next to (theory p + 1 or p).
    offset = 1 if metric == "l2" else 0
    for study in plotted():
        coarse = getattr(study.results[-2].errors, metric)
        fine = getattr(study.results[-1].errors, metric)
        assert math.log2(coarse / fine) == pytest.approx(study.order + offset, abs=0.05)


@pytest.mark.parametrize("metric", METRICS)
def test_the_figure_keeps_its_margins(metric: str, check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_convergence(metric))


def test_the_study_cache_is_the_one_plotted() -> None:
    # Property: the figure reads the same studies the converge step prints.
    assert all(any(s is t for t in studies()) for s in plotted())
