"""Checks for the weak-form figure: residual, test function, product."""

from __future__ import annotations

import pytest

from app.figures.concepts import (
    PRODUCT_FRAME,
    RESIDUAL,
    RESIDUAL_FRAME,
    TEST,
    TEST_FRAME,
    draw_weak_form,
)
from app.figures.conftest import (
    LayoutCheck,
    TextsById,
    line_points,
    text_position,
)


def test_the_product_is_the_residual_times_the_test_function() -> None:
    # Property: at every plotted x the third curve is r(x) v(x).
    figure = draw_weak_form()
    r = line_points(figure, "residual")
    v = line_points(figure, "test")
    p = line_points(figure, "product")
    for (px, ry), (_, vy), (prx, py) in zip(r, v, p, strict=True):
        x = (px - RESIDUAL_FRAME.left) / RESIDUAL_FRAME.width
        assert (prx - PRODUCT_FRAME.left) / PRODUCT_FRAME.width == pytest.approx(x)
        r_value = RESIDUAL_FRAME.y_range[0] + (
            (ry - RESIDUAL_FRAME.bottom) / RESIDUAL_FRAME.height
        ) * (RESIDUAL_FRAME.y_range[1] - RESIDUAL_FRAME.y_range[0])
        v_value = TEST_FRAME.y_range[0] + (
            (vy - TEST_FRAME.bottom) / TEST_FRAME.height
        ) * (TEST_FRAME.y_range[1] - TEST_FRAME.y_range[0])
        p_value = PRODUCT_FRAME.y_range[0] + (
            (py - PRODUCT_FRAME.bottom) / PRODUCT_FRAME.height
        ) * (PRODUCT_FRAME.y_range[1] - PRODUCT_FRAME.y_range[0])
        assert p_value == pytest.approx(r_value * v_value, abs=1e-5)


def test_the_residual_is_the_equation_applied_to_the_trial_function() -> None:
    # Property: r = (EA u_h')' + q for u_h = x - 0.35 x^2 - 0.2 x^3, EA = q = 1.
    assert RESIDUAL(0.0) == pytest.approx(0.3)
    assert RESIDUAL(1.0) == pytest.approx(-0.9)
    assert TEST(0.0) == 0.0


def test_the_panels_run_residual_test_product_from_left_to_right(
    texts_by_id: TextsById,
) -> None:
    # Property: the three titles stand left to right in the order of the sentence.
    figure = draw_weak_form()
    xs = [
        text_position(figure, f"title-{n}")[0] for n in ("residual", "test", "product")
    ]
    assert xs == sorted(xs)
    assert "-0.300" in texts_by_id(figure)["integral"]


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_weak_form())
