"""Lecture: Gauss rules on the reference triangle, direct and collapsed."""

from __future__ import annotations

from collections.abc import Mapping

from app.numeric.quadrature import AreaRule, line_rule

# Weights sum to the area 1/2 of the reference triangle
TRIANGLE_RULES: Mapping[int, AreaRule] = {
    1: AreaRule(points=((1 / 3, 1 / 3),), weights=(1 / 2,)),
    3: AreaRule(
        points=((1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3)),
        weights=(1 / 6, 1 / 6, 1 / 6),
    ),
}


def collapsed_triangle_rule(n: int) -> AreaRule:
    """The n x n Gauss rule on the square, collapsed onto the triangle.

    xi1 = (1 + s) / 2, xi2 = (1 + t)(1 - s) / 4, so the Jacobian of the
    collapse is (1 - s) / 8; the rule is exact to total degree 2n - 2.
    """
    line = line_rule(n)
    points = []
    weights = []
    for s, ws in zip(line.points, line.weights, strict=True):
        for t, wt in zip(line.points, line.weights, strict=True):
            points.append(((1 + s) / 2, (1 + t) * (1 - s) / 4))
            weights.append(ws * wt * (1 - s) / 8)
    return AreaRule(points=tuple(points), weights=tuple(weights))
