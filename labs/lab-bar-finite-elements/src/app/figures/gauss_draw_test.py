"""Checks for the Gauss-rule figure: bar height is the weight."""

from __future__ import annotations

import pytest
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.conftest import LayoutCheck, text_position
from app.figures.gauss_draw import FRAMES, WEIGHT_UNITS, draw_gauss_rules
from app.numeric.quadrature import RULES


def _bars(figure: Figure, n: int) -> list[Rectangle]:
    """Returns the bars of the n-point rule, in order of their id."""
    found = figure.findobj(Rectangle)
    named = {r.get_gid(): r for r in found if r.get_gid()}
    return [named[f"bar-{n}-{k}"] for k in range(1, n + 1)]


@pytest.mark.parametrize("n", [1, 2, 3])
def test_each_bar_is_as_high_as_its_weight_and_stands_at_its_point(n: int) -> None:
    # Property: bar k of the n-point rule is omega_k tall, centred on xi_k.
    figure = draw_gauss_rules()
    rule = RULES[n]
    for bar, point, weight in zip(
        _bars(figure, n), rule.points, rule.weights, strict=True
    ):
        assert bar.get_height() == pytest.approx(weight * WEIGHT_UNITS, abs=1e-5)
        centre = bar.get_x() + bar.get_width() / 2
        assert centre == pytest.approx(FRAMES[n].px(point), abs=1e-5)


def test_the_rules_stand_one_two_three_from_left_to_right() -> None:
    # Property: the panels are ordered by the number of points.
    figure = draw_gauss_rules()
    xs = [text_position(figure, f"title-{n}")[0] for n in (1, 2, 3)]
    assert xs == sorted(xs)


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_gauss_rules())
