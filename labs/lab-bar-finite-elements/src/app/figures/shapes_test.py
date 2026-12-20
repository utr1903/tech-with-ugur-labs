"""Checks for the shape-function figure: hats and quadratic functions."""

from __future__ import annotations

import pytest

from app.figures.conftest import LayoutCheck, line_points, text_position
from app.figures.shapes import (
    ELEMENTS,
    HAT_FRAME,
    QUADRATIC_FRAME,
    draw_shape_functions,
)


def test_each_hat_peaks_at_one_at_its_own_node_and_is_zero_at_its_neighbours() -> None:
    # Property: psi_i(x_j) = 1 if i = j and 0 at the neighbouring nodes;
    # the hat is drawn only on the elements that touch node i.
    figure = draw_shape_functions()
    for i in range(1, ELEMENTS + 2):
        points = line_points(figure, f"hat-{i}")
        first = max(1, i - 1)
        assert len(points) == min(ELEMENTS + 1, i + 1) - first + 1
        for j, (x, y) in enumerate(points, start=first):
            assert x == pytest.approx(HAT_FRAME.px((j - 1) / ELEMENTS))
            value = HAT_FRAME.y_range[0] + (
                (y - HAT_FRAME.bottom) / HAT_FRAME.height
            ) * (HAT_FRAME.y_range[1] - HAT_FRAME.y_range[0])
            assert value == pytest.approx(1.0 if i == j else 0.0, abs=1e-5)


def test_the_quadratic_functions_are_one_at_their_own_node() -> None:
    # Property: psi_a(xi_b) = 1 if a = b else 0 at xi = -1, 0, 1.
    figure = draw_shape_functions()
    for a in (1, 2, 3):
        points = line_points(figure, f"quadratic-{a}")
        xi_index = {1: 0, 2: len(points) // 2, 3: len(points) - 1}
        for b, index in xi_index.items():
            y = points[index][1]
            value = QUADRATIC_FRAME.y_range[0] + (
                (y - QUADRATIC_FRAME.bottom) / QUADRATIC_FRAME.height
            ) * (QUADRATIC_FRAME.y_range[1] - QUADRATIC_FRAME.y_range[0])
            assert value == pytest.approx(1.0 if a == b else 0.0, abs=1e-5)


def test_the_hats_stand_left_of_the_quadratic_functions() -> None:
    # Property: the mesh panel is the left one, the reference element the right.
    figure = draw_shape_functions()
    assert (
        text_position(figure, "title-hats")[0]
        < text_position(figure, "title-quadratic")[0]
    )


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_shape_functions())
