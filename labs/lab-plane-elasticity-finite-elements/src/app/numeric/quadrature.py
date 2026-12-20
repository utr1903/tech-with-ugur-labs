"""Lecture: Gauss rules on the line and on the square, and their exact degrees."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from app.errors import QuadratureError


@dataclass(frozen=True)
class GaussRule:
    """Points xi_k in [-1, 1] and weights omega_k of one Gauss rule."""

    points: tuple[float, ...]
    weights: tuple[float, ...]


@dataclass(frozen=True)
class AreaRule:
    """Points (xi1, xi2) and weights of a rule over a reference area."""

    points: tuple[tuple[float, float], ...]
    weights: tuple[float, ...]


_INNER = math.sqrt(3 / 7 - 2 / 7 * math.sqrt(6 / 5))
_OUTER = math.sqrt(3 / 7 + 2 / 7 * math.sqrt(6 / 5))
_W_INNER = (18 + math.sqrt(30)) / 36
_W_OUTER = (18 - math.sqrt(30)) / 36

# The one to four point rules, typed as numbers (derived later in SymPy)
LINE_RULES: Mapping[int, GaussRule] = {
    1: GaussRule(points=(0.0,), weights=(2.0,)),
    2: GaussRule(points=(-1 / math.sqrt(3), 1 / math.sqrt(3)), weights=(1.0, 1.0)),
    3: GaussRule(
        points=(-math.sqrt(3 / 5), 0.0, math.sqrt(3 / 5)),
        weights=(5 / 9, 8 / 9, 5 / 9),
    ),
    4: GaussRule(
        points=(-_OUTER, -_INNER, _INNER, _OUTER),
        weights=(_W_OUTER, _W_INNER, _W_INNER, _W_OUTER),
    ),
}


def line_rule(n: int) -> GaussRule:
    """The n-point rule on [-1, 1], n = 1 to 4."""
    if n not in LINE_RULES:
        raise QuadratureError(f"the lab has line rules of 1 to 4 points, not {n}")
    return LINE_RULES[n]


def square_rule(n: int) -> AreaRule:
    """The n x n product rule on [-1, 1] x [-1, 1]."""
    line = line_rule(n)
    points = []
    weights = []
    for xi1, w1 in zip(line.points, line.weights, strict=True):
        for xi2, w2 in zip(line.points, line.weights, strict=True):
            points.append((xi1, xi2))
            weights.append(w1 * w2)
    return AreaRule(points=tuple(points), weights=tuple(weights))  # (50)


def claimed_degree(rule_name: str) -> int:
    """The total degree a named rule claims to integrate exactly.

    Names: line-n and square-n (2n - 1), triangle-1 (1), triangle-3 (2),
    collapsed-n (2n - 2).
    """
    kind, _, count = rule_name.partition("-")
    if not count.isdigit():
        raise QuadratureError(f"unknown rule name {rule_name!r}")
    n = int(count)
    if n < 1:
        raise QuadratureError(f"unknown rule name {rule_name!r}")
    if kind in ("line", "square"):
        return 2 * n - 1
    if kind == "collapsed":
        return 2 * n - 2
    if kind == "triangle" and n in (1, 3):
        return 1 if n == 1 else 2
    raise QuadratureError(f"unknown rule name {rule_name!r}")
