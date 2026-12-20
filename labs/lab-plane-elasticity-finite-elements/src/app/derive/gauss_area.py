"""Lecture: Gauss rules on the triangle and the square, from exactness.

On the triangle the rule must integrate every monomial xi_1^p1 xi_2^p2
of total degree up to its claim; a symmetric ansatz keeps the unknowns
few. On the square the rule is the product of two line rules, so it is
exact for p1 and p2 each up to 2n - 1, whatever their sum.
"""

from __future__ import annotations

from functools import cache

import sympy as sp

from app.derive.element_symbols import area_point, area_weight
from app.derive.gauss import derive_gauss_line, line_rule_exact
from app.derive.gauss_steps import square_steps, triangle_steps
from app.derive.model import Derivation
from app.derive.symbols import XI1, XI2
from app.errors import QuadratureError

A = sp.Symbol("a", positive=True)
OMEGA = sp.Symbol("ω", positive=True)
type Point = tuple[sp.Expr, sp.Expr]


def triangle_integral(p1: int, p2: int) -> sp.Integral:
    """The integral of xi_1^p1 xi_2^p2 over the reference triangle."""
    return sp.Integral(XI1**p1 * XI2**p2, (XI2, 0, 1 - XI1), (XI1, 0, 1))


def monomials(degree: int) -> tuple[tuple[int, int], ...]:
    """Every exponent pair (p1, p2) of total degree up to `degree`."""
    return tuple((p1, d - p1) for d in range(degree + 1) for p1 in range(d, -1, -1))


def triangle_ansatz(points: int) -> tuple[Point, ...]:
    """(a, a) for one point; (a, a), (1 - 2a, a), (a, 1 - 2a) for three."""
    if points == 1:
        return ((A, A),)
    return ((A, A), (1 - 2 * A, A), (A, 1 - 2 * A))


def rule_sum(
    points: tuple[Point, ...], weights: tuple[sp.Expr, ...], p1: int, p2: int
) -> sp.Expr:
    """sum_c omega^(c) xi_1^(c)^p1 xi_2^(c)^p2, (50) with det J = 1."""
    # (50) integral of g ~ sum_c omega^(c) g(xi^(c))
    return sp.expand(
        sum(w * x**p1 * z**p2 for (x, z), w in zip(points, weights, strict=True))
    )


@cache
def _triangle(points: int) -> tuple[list[sp.Eq], tuple[sp.Expr, ...], sp.Expr]:
    """The equations, the values of a that solve them, and omega."""
    degree = 1 if points == 1 else 2
    ansatz = triangle_ansatz(points)
    weights = (OMEGA,) * points
    equations = [
        sp.Eq(triangle_integral(p1, p2).doit(), rule_sum(ansatz, weights, p1, p2))
        for p1, p2 in monomials(degree)
    ]
    solutions = sp.solve(equations, [A, OMEGA], dict=True)
    omegas = {s[OMEGA] for s in solutions}
    if not solutions or len(omegas) != 1:
        raise QuadratureError(
            f"the {points}-point triangle equations have no single weight"
        )
    return equations, tuple(sorted(s[A] for s in solutions)), omegas.pop()


def _first_missed(points: tuple[Point, ...], weights: tuple[sp.Expr, ...]) -> int:
    """The lowest total degree with a monomial the rule integrates wrongly."""
    for degree in range(6):
        for p1, p2 in monomials(degree):
            if rule_sum(points, weights, p1, p2) != triangle_integral(p1, p2).doit():
                return degree
    raise QuadratureError("the triangle rule is exact beyond degree 5")


def derive_gauss_triangle(points: int) -> Derivation:
    """The 1- or 3-point triangle rule from the symmetric ansatz."""
    if points not in (1, 3):
        raise QuadratureError(
            f"the lab derives triangle rules of 1 or 3 points, not {points}"
        )
    equations, solutions, omega = _triangle(points)
    a = solutions[0]  # the interior choice: 1/3 for one point, 1/6 for three
    rule = tuple((x.subs(A, a), z.subs(A, a)) for x, z in triangle_ansatz(points))
    weights = (omega,) * points
    missed = _first_missed(rule, weights)
    general = tuple(
        sp.Eq(
            triangle_integral(p1, p2),
            sum(
                area_weight(c) * area_point(c, 1) ** p1 * area_point(c, 2) ** p2
                for c in range(1, points + 1)
            ),
        )
        for p1, p2 in monomials(1 if points == 1 else 2)
    )
    return Derivation(
        topic=f"gauss-triangle-{points}",
        title=f"The {points}-point rule on the triangle",
        steps=triangle_steps(
            general=general,
            ansatz=triangle_ansatz(points),
            equations=tuple(equations),
            solutions=solutions,
            rule=rule,
            omega=omega,
            missed=missed,
        ),
        result={
            "points": rule,
            "weights": weights,
            "solutions": solutions,
            "first_missed_degree": missed,
        },
    )


def square_rule_exact(n: int) -> tuple[tuple[Point, ...], tuple[sp.Expr, ...]]:
    """The n x n product rule: xi_1 runs over the line rule, xi_2 inside it."""
    line_points, line_weights = line_rule_exact(n)
    points = tuple((p, q) for p in line_points for q in line_points)
    weights = tuple(sp.expand(v * w) for v in line_weights for w in line_weights)
    return points, weights


def derive_gauss_square() -> Derivation:
    """Product rules n x n, n = 1 to 4; exact per variable up to 2n - 1."""
    rules = {n: square_rule_exact(n) for n in (1, 2, 3, 4)}
    per_variable = {
        n: derive_gauss_line(n).result["first_missed_degree"] - 1 for n in rules
    }
    points, weights = rules[2]
    checks = {
        (p1, p2): (
            rule_sum(points, weights, p1, p2),
            sp.integrate(XI1**p1 * XI2**p2, (XI1, -1, 1), (XI2, -1, 1)),
        )
        for p1, p2 in ((3, 3), (2, 2), (4, 0))
    }
    return Derivation(
        topic="gauss-square",
        title="Gauss rules on the square: products of line rules",
        steps=square_steps(rule_2=rules[2], checks=checks),
        result={
            "rules": rules,
            "exact_per_variable": per_variable,
            "checks_2x2": checks,
        },
    )
