"""Lecture: Gauss points on the reference triangle and the reference square.

The triangle has the 1- and 3-point rules, the square the 1 x 1, 2 x 2
and 3 x 3 product rules. Every marker is a disc whose area is
proportional to its weight, so the heaviest points are the largest.
Within a panel the weights add up to the area of the reference element.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from matplotlib.figure import Figure
from matplotlib.patches import Circle

from app.figures.drawing import down_canvas, outline, rounded
from app.figures.parts import (
    BLUE,
    INK,
    ORANGE,
    SLICE_FILL,
    SMALL_POINTS,
    WIDTH_INCHES,
    label,
)
from app.numeric.quadrature import AreaRule, square_rule
from app.numeric.triangle_rules import TRIANGLE_RULES

WIDE = 15.0
HIGH = 11.8
SIDE = 3.0
# Page area of a marker per unit of weight, one constant for every panel,
# so areas compare across panels as well as within one.
# Small enough that the 3 x 3 rule's edge-middle markers (weight 40/81, at
# 0.775 of the half side) stay inside the square with their outline:
# radius 0.32 against 0.34 to the edge.
AREA_PER_WEIGHT = 0.65


@dataclass(frozen=True)
class Panel:
    """A reference element on the page: its shape, corner and size."""

    shape: str
    rule_name: str
    left: float
    top: float

    def page(self, xi: tuple[float, float]) -> tuple[float, float]:
        """Returns where reference point `xi` lies, xi_2 growing downwards."""
        if self.shape == "triangle":
            return self.left + SIDE * xi[0], self.top + SIDE * xi[1]
        return (
            self.left + SIDE * (xi[0] + 1) / 2,
            self.top + SIDE * (xi[1] + 1) / 2,
        )

    def corners(self) -> list[tuple[float, float]]:
        """Returns the corners of the element on the page."""
        if self.shape == "triangle":
            return [self.page(p) for p in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))]
        return [self.page(p) for p in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


PANELS: dict[str, Panel] = {
    "triangle-1": Panel("triangle", "1", 1.0, 1.6),
    "triangle-3": Panel("triangle", "3", 5.6, 1.6),
    "square-1": Panel("square", "1", 1.0, 7.0),
    "square-2": Panel("square", "2", 5.6, 7.0),
    "square-3": Panel("square", "3", 10.2, 7.0),
}
TITLES = {
    "triangle-1": "triangle, 1 point",
    "triangle-3": "triangle, 3 points",
    "square-1": r"square, $1 \times 1$ (1 point)",
    "square-2": r"square, $2 \times 2$ (4 points)",
    "square-3": r"square, $3 \times 3$ (9 points)",
}


def rule_of(panel: str) -> AreaRule:
    """Returns the quadrature rule drawn in panel `panel`."""
    spec = PANELS[panel]
    n = int(spec.rule_name)
    return TRIANGLE_RULES[n] if spec.shape == "triangle" else square_rule(n)


def _fraction(weight: float) -> str:
    """Writes `weight` as a fraction, as the lab's rules are rational."""
    value = Fraction(weight).limit_denominator(100)
    if value.denominator == 1:
        return f"{value.numerator}"
    return f"{value.numerator}/{value.denominator}"


def _weights_text(weights: tuple[float, ...]) -> str:
    """Lists the distinct weights of a rule in order of first appearance."""
    seen: list[str] = []
    for weight in weights:
        text = _fraction(weight)
        if text not in seen:
            seen.append(text)
    return r"$\omega^{(c)} = " + r",\ ".join(seen) + "$"


def draw_gauss_points() -> Figure:
    """Draws the five panels, each marker's area as its weight."""
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, HIGH)
    for name, panel in PANELS.items():
        rule = rule_of(name)
        outline(axis, panel.corners(), f"element-{name}", fill=SLICE_FILL)
        for k, (point, weight) in enumerate(
            zip(rule.points, rule.weights, strict=True), start=1
        ):
            (centre,) = rounded([panel.page(point)])
            radius = math.sqrt(AREA_PER_WEIGHT * weight / math.pi)
            axis.add_patch(
                Circle(
                    centre,
                    round(radius, 6),
                    facecolor=BLUE,
                    edgecolor=INK,
                    linewidth=1.2,
                    gid=f"point-{name}-{k}",
                )
            )
        middle = panel.left + SIDE / 2
        label(axis, middle, panel.top - 0.6, TITLES[name])
        label(
            axis,
            middle,
            panel.top + SIDE + 0.55,
            _weights_text(rule.weights),
            points=SMALL_POINTS,
        )
    label(axis, 12.0, 2.6, r"marker area $\propto \omega^{(c)}$", colour=ORANGE)
    label(
        axis,
        12.0,
        3.3,
        r"the weights add up to the area",
        points=SMALL_POINTS,
    )
    label(
        axis,
        WIDE / 2,
        11.3,
        r"reference coordinates, $\xi_1$ to the right, $\xi_2$ down (like $z$)",
        points=SMALL_POINTS,
    )
    return figure
