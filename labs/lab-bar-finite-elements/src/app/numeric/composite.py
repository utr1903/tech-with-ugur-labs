"""Lecture: convergence rates: the lab's Gauss rule on equal sub-intervals, for
measuring the error.

An error is an integral of a function that is not a polynomial of the
element's degree, so each element is cut into equal parts and the 3-point
rule of (23) is applied to every part.
"""

from __future__ import annotations

from collections.abc import Callable

from app.numeric.quadrature import RULES

PARTS_PER_ELEMENT = 4


def composite(
    left: float, right: float, parts: int, g: Callable[[float], float]
) -> float:
    """Integral of `g` over [left, right], 3-point rule on `parts` equal parts."""
    rule = RULES[3]
    width = (right - left) / parts
    total = 0.0
    for part in range(parts):
        start = left + part * width
        for point, weight in zip(rule.points, rule.weights, strict=True):
            # (23) on one part: x = start + (xi + 1) width / 2, dx = (width / 2) d xi
            total += weight * g(start + (point + 1) * width / 2) * width / 2
    return total
