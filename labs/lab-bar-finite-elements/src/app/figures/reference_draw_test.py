"""Checks for the reference-element figure and its mapping."""

from __future__ import annotations

import pytest

from app.figures.conftest import LayoutCheck, line_points, text_position
from app.figures.reference_draw import (
    PHYSICAL,
    REFERENCE,
    X_LEFT,
    X_RIGHT,
    draw_reference_element,
)


def test_each_connector_runs_from_xi_to_its_x_of_xi() -> None:
    # Property: the connector of xi = -1, 0, 1 starts at xi on the upper
    # line and ends at x(xi) = sum_a psi_a(xi) x_a on the lower one.
    figure = draw_reference_element()
    for name, xi, x in (
        ("map-left", -1.0, X_LEFT),
        ("map-middle", 0.0, (X_LEFT + X_RIGHT) / 2),
        ("map-right", 1.0, X_RIGHT),
    ):
        (sx, sy), (ex, ey) = line_points(figure, name)
        assert sx == pytest.approx(REFERENCE.px(xi))
        assert ex == pytest.approx(PHYSICAL.px(x))
        assert sy > ey


def test_the_element_is_not_at_the_origin() -> None:
    # Property: x_1 is not 0 and the length is not 1, so the picture shows
    # that the mapping carries both a shift and a scale.
    assert X_LEFT > 0.0
    assert X_RIGHT - X_LEFT != 1.0


def test_local_numbers_stand_above_and_global_numbers_below() -> None:
    # Property: the reference line is above the physical one, local
    # numbers over the first, global numbers under the second.
    figure = draw_reference_element()
    assert text_position(figure, "local-1")[1] > text_position(figure, "x-1")[1]
    assert text_position(figure, "global-1")[1] < text_position(figure, "x-1")[1]
    assert text_position(figure, "local-1")[0] < text_position(figure, "local-2")[0]


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_reference_element())
