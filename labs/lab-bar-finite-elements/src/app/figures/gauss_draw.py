"""Lecture: Gauss quadrature: the points and weights of the 1-, 2- and 3-point rules.

Equation (23) replaces an integral over -1 <= xi <= 1 by a sum of
weights omega_k times values at points xi_k. Each rule is drawn as bars
standing on the points; the height of a bar is its weight, and the
weights of a rule add up to 2, the length of the interval.
"""

from __future__ import annotations

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.frame import Frame, baseline
from app.figures.parts import BLUE, INK, SMALL_POINTS, canvas, label
from app.numeric.quadrature import RULES

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 6.5
BOTTOM = 1.6
# Page units of bar height per unit of weight.
WEIGHT_UNITS = 1.5
BAR_WIDTH = 0.28
FRAMES = {
    n: Frame(left, BOTTOM, 3.2, 0.0, (-1.0, 1.0), (0.0, 1.0))
    for n, left in ((1, 0.8), (2, 5.4), (3, 10.0))
}


def _value(number: float) -> str:
    """Writes `number` with three decimals, without trailing zeros."""
    text = f"{round(number, 3):.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def draw_gauss_rules() -> Figure:
    """Draws one panel per rule, bars as high as their weights."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    for n, frame in FRAMES.items():
        rule = RULES[n]
        baseline(axis, frame, gid=f"baseline-{n}")
        for k, (point, weight) in enumerate(
            zip(rule.points, rule.weights, strict=True), start=1
        ):
            axis.add_patch(
                Rectangle(
                    (frame.px(point) - BAR_WIDTH / 2, BOTTOM),
                    BAR_WIDTH,
                    weight * WEIGHT_UNITS,
                    facecolor=BLUE,
                    edgecolor=INK,
                    linewidth=1.0,
                    gid=f"bar-{n}-{k}",
                )
            )
            top = BOTTOM + weight * WEIGHT_UNITS
            label(
                axis,
                frame.px(point),
                top + 0.35,
                f"${_value(weight)}$",
                points=SMALL_POINTS,
            )
            label(
                axis,
                frame.px(point),
                BOTTOM - 0.4,
                f"${_value(point)}$",
                points=SMALL_POINTS,
            )
        label(axis, frame.left + frame.width / 2, 6.0, f"$n = {n}$", gid=f"title-{n}")
        label(
            axis,
            frame.left + frame.width / 2,
            5.55,
            f"exact to degree {2 * n - 1}",
            points=SMALL_POINTS,
        )
    label(
        axis,
        WIDE / 2,
        0.5,
        r"bar position $\xi_k$ (below), bar height = weight $\omega_k$ (above)",
        points=SMALL_POINTS,
    )
    return figure
