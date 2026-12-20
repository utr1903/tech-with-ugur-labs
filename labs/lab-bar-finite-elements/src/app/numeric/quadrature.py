"""Lecture: Gauss quadrature: Gauss rules and the choice of the smallest exact one.

A rule with n points integrates every polynomial up to degree 2n - 1
exactly, so the degree of the integrand decides n.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from app.errors import QuadratureError
from app.numeric.poly import Poly

MOST_POINTS = 3


@dataclass(frozen=True)
class GaussRule:
    """Points xi_k in [-1, 1] and weights omega_k of one Gauss rule."""

    points: tuple[float, ...]
    weights: tuple[float, ...]


# Points and weights as derived from the exactness conditions
RULES: Mapping[int, GaussRule] = {
    1: GaussRule(points=(0.0,), weights=(2.0,)),
    2: GaussRule(
        points=(-1 / math.sqrt(3), 1 / math.sqrt(3)),
        weights=(1.0, 1.0),
    ),
    3: GaussRule(
        points=(-math.sqrt(3 / 5), 0.0, math.sqrt(3 / 5)),
        weights=(5 / 9, 8 / 9, 5 / 9),
    ),
}


def integrate(rule: GaussRule, g: Callable[[float], float]) -> float:
    """Integral of `g` over [-1, 1] by the rule."""
    # (23) integral of g over [-1, 1] ~ sum_k omega_k g(xi_k)
    total = 0.0
    for point, weight in zip(rule.points, rule.weights, strict=True):
        total += weight * g(point)
    return total


def stiffness_degree(order: int, stiffness: Poly) -> int:
    """Degree of the integrand of (21): deg EA + 2 (p - 1)."""
    return stiffness.degree + 2 * (order - 1)


def load_degree(order: int, load: Poly) -> int:
    """Degree of the integrand of (22): deg q + p."""
    return load.degree + order


def points_needed(degree: int) -> int:
    """Smallest n with 2n - 1 >= degree, at least 1; above 3 points is refused."""
    needed = max(1, -(-(degree + 1) // 2))
    if needed > MOST_POINTS:
        raise QuadratureError(
            f"an integrand of degree {degree} needs {needed} Gauss points; "
            f"the lab has rules for 1 to {MOST_POINTS}"
        )
    return needed


def rule_for(order: int, stiffness: Poly, load: Poly) -> GaussRule:
    """The smallest rule exact for both integrands of an element."""
    degree = max(stiffness_degree(order, stiffness), load_degree(order, load))
    return RULES[points_needed(degree)]
