"""Lecture: Gauss rules on the triangle and the square: the recorded steps.

Kept apart from the algebra in `gauss_area.py` so each file reads on its own.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import area_weight
from app.derive.model import Step
from app.derive.symbols import XI1, XI2

A = sp.Symbol("a", positive=True)
OMEGA = sp.Symbol("ω", positive=True)
P1 = sp.Symbol("p_1", integer=True)
P2 = sp.Symbol("p_2", integer=True)
N = sp.Symbol("n", integer=True)
RULE = sp.Function("Q")
type Point = tuple[sp.Expr, sp.Expr]


def _points(rule: tuple[Point, ...]) -> tuple[sp.Eq, ...]:
    """xi^(c) = (xi_1, xi_2) for every point, as equations."""
    return tuple(
        sp.Eq(sp.Symbol(f"ξ^({c})"), sp.Tuple(*p)) for c, p in enumerate(rule, 1)
    )


def triangle_steps(
    *,
    general: tuple[sp.Eq, ...],
    ansatz: tuple[Point, ...],
    equations: tuple[sp.Eq, ...],
    solutions: tuple[sp.Expr, ...],
    rule: tuple[Point, ...],
    omega: sp.Expr,
    missed: int,
) -> tuple[Step, ...]:
    """Exactness, ansatz, equations, solutions, the rule, the first miss."""
    n = len(ansatz)
    return (
        Step(
            "Exactness on the triangle",
            general,
            "Every monomial xi_1^p1 xi_2^p2 up to the claimed total degree; the "
            "integral of the monomial is p1! p2! / (p1 + p2 + 2)!.",
        ),
        Step(
            "Symmetric ansatz",
            _points(ansatz)
            + tuple(sp.Eq(area_weight(c), OMEGA) for c in range(1, n + 1)),
            "The points are permuted by the triangle's symmetries, with one "
            "weight: two unknowns, a and omega.",
        ),
        Step(
            "Equations that remain",
            equations,
            "Integrals evaluated; the ansatz makes several equations the same.",
        ),
        Step(
            "Solutions",
            tuple(sp.Eq(A, a) for a in solutions) + (sp.Eq(OMEGA, omega),),
            "With three points both a = 1/6 and a = 1/2 solve them (a = 1/2 "
            "puts the points at the edge midpoints); the lab uses a = 1/6."
            if n == 3
            else "One point: the centroid with the whole area as weight.",
        ),
        Step(
            "The rule",
            _points(rule),
            f"Weights {omega} each, summing to the area 1/2.",
        ),
        Step(
            f"Exact to degree {missed - 1}",
            (sp.Eq(sp.Symbol("first missed degree"), missed),),
            f"A monomial of total degree {missed} is integrated wrongly.",
        ),
    )


def square_steps(
    *,
    rule_2: tuple[tuple[Point, ...], tuple[sp.Expr, ...]],
    checks: dict[tuple[int, int], tuple[sp.Expr, sp.Expr]],
) -> tuple[Step, ...]:
    """The product, the 2x2 rule, exact per variable, not by total degree."""
    k, m = sp.symbols("k m", integer=True)
    product = sp.Eq(
        sp.Integral(XI1**P1 * XI2**P2, (XI1, -1, 1), (XI2, -1, 1)),
        sp.Sum(sp.Symbol("ω^(k)") * sp.Symbol("ξ^(k)") ** P1, (k, 1, N))
        * sp.Sum(sp.Symbol("ω^(m)") * sp.Symbol("ξ^(m)") ** P2, (m, 1, N)),
    )
    points, weights = rule_2
    return (
        Step(
            "The product of two line rules",
            (product,),
            "omega^(c) = omega^(k) omega^(m) at xi^(c) = (xi^(k), xi^(m)), two line "
            "points: the double sum "
            "factors, so each factor is exact for its exponent up to 2n - 1.",
        ),
        Step(
            "The 2x2 rule",
            _points(points)
            + tuple(sp.Eq(area_weight(c), w) for c, w in enumerate(weights, 1)),
            "Part 2's two-point rule in each direction; weights sum to the area 4.",
        ),
        Step(
            "Exact per variable, not by total degree",
            tuple(
                sp.Eq(RULE(XI1**p1 * XI2**p2), rule)
                for (p1, p2), (rule, _) in checks.items()
            )
            + tuple(
                sp.Eq(sp.Integral(XI1**p1 * XI2**p2, (XI1, -1, 1), (XI2, -1, 1)), exact)
                for (p1, p2), (_, exact) in checks.items()
            ),
            "Q is the 2x2 rule's sum. xi_1^3 xi_2^3 (total degree 6) and "
            "xi_1^2 xi_2^2 are exact; xi_1^4 (degree 4) is not.",
        ),
        Step(
            "Every rule of the lab",
            (sp.Eq(sp.Symbol("p_max"), 2 * N - 1),),
            "The n x n rule is exact while p_1 and p_2 are both at most p_max; "
            "n = 1 to 4: degree 1, 3, 5, 7 in each variable.",
        ),
    )
