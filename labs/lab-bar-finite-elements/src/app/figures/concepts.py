"""Lecture: the weak form: a residual, a test function and their product.

A trial function u_h that does not solve the equation leaves a residual
r = (EA u_h')' + q. The weak form (14) asks that the integral of r v
over the bar vanish for every test function v; the figure draws r, one
v and the product whose area that integral is.
"""

from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure
from numpy.polynomial import Polynomial

from app.figures.frame import Frame, baseline, curve, padded, tidy
from app.figures.parts import BLUE, ORANGE, SMALL_POINTS, canvas, label

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 6.2
PANEL_WIDTH = 3.3
PANEL_BOTTOM = 1.9
PANEL_HEIGHT = 3.0

# The bar is 0 <= x <= L, drawn as 0 <= x <= 1; EA = q = 1.
STIFFNESS = 1.0
LOAD = 1.0
# The trial function: zero at the fixed end, but not the solution.
TRIAL = Polynomial([0.0, 1.0, -0.35, -0.2])
# The test function: zero at the fixed end, one at the free end.
TEST = Polynomial([0.0, 2.0, -1.0])
# r = (EA u_h')' + q
RESIDUAL = STIFFNESS * TRIAL.deriv(2) + LOAD
PRODUCT = RESIDUAL * TEST

_XS = np.linspace(0.0, 1.0, 101)


def _frame(left: float, values: Polynomial) -> Frame:
    """Returns the panel at page position `left` showing `values` over 0..1."""
    low, high = padded([float(v) for v in tidy(values(_XS))])
    return Frame(left, PANEL_BOTTOM, PANEL_WIDTH, PANEL_HEIGHT, (0.0, 1.0), (low, high))


RESIDUAL_FRAME = _frame(0.7, RESIDUAL)
TEST_FRAME = _frame(5.2, TEST)
PRODUCT_FRAME = _frame(9.7, PRODUCT)


def _panel(
    figure: Figure, frame: Frame, values: Polynomial, name: str, title: str
) -> None:
    """Draws one panel: its baseline, curve, end labels and title."""
    (axis,) = figure.axes
    baseline(axis, frame, gid=f"baseline-{name}", y=0.0)
    curve(axis, frame, _XS, values(_XS), gid=name, colour=BLUE)
    label(axis, frame.left, PANEL_BOTTOM - 0.35, "$0$", points=SMALL_POINTS)
    label(
        axis, frame.left + frame.width, PANEL_BOTTOM - 0.35, "$L$", points=SMALL_POINTS
    )
    label(axis, frame.left + frame.width / 2, 5.6, title, gid=f"title-{name}")


def _shade(figure: Figure) -> None:
    """Shades the product's area: blue where it is positive, orange where negative."""
    (axis,) = figure.axes
    xs = [PRODUCT_FRAME.px(x) for x in tidy(_XS)]
    ys = np.array([PRODUCT_FRAME.py(y) for y in tidy(PRODUCT(_XS))])
    zero = PRODUCT_FRAME.py(0.0)
    for name, colour, where in (
        ("area-positive", BLUE, ys >= zero),
        ("area-negative", ORANGE, ys <= zero),
    ):
        axis.fill_between(
            xs,
            zero,
            ys,
            where=where,
            interpolate=True,
            color=colour,
            alpha=0.35,
            linewidth=0,
            gid=name,
        )


def draw_weak_form() -> Figure:
    """Draws r, v and r v side by side, with the integral of r v below."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    _panel(
        figure, RESIDUAL_FRAME, RESIDUAL, "residual", r"residual $r = (EAu_h')' + q$"
    )
    _panel(figure, TEST_FRAME, TEST, "test", "test function $v$")
    _panel(figure, PRODUCT_FRAME, PRODUCT, "product", "product $r\\,v$")
    _shade(figure)
    label(axis, 4.6, 3.4, r"$\times$", points=20)
    label(axis, 9.1, 3.4, "$=$", points=20)
    # (14) the weak form needs this integral to be 0 for every v
    area = float((PRODUCT.integ()(1.0)) - PRODUCT.integ()(0.0))
    label(
        axis, 7.0, 0.9, rf"$\int_0^L r\,v\,\mathrm{{d}}x = {area:.3f}$", gid="integral"
    )
    label(
        axis,
        7.0,
        0.35,
        "not zero for this $u_h$; the weak form asks for zero for every $v$",
        points=SMALL_POINTS,
        gid="caption",
    )
    return figure
