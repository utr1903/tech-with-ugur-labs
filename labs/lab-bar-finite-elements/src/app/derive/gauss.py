"""Lecture: Gauss quadrature: Gauss points and weights from exactness conditions.

An n-point rule has 2n unknowns (n points, n weights); asking it to
integrate xi^m exactly for m = 0 .. 2n - 1 gives 2n equations.
"""

from __future__ import annotations

from collections.abc import Callable

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import XI, gauss_point, gauss_weight
from app.errors import QuadratureError

S = sp.Symbol("s", positive=True)


def _exactness(n: int, points: list[sp.Expr], weights: list[sp.Expr]) -> list[sp.Eq]:
    """The equations: integral of xi^m = sum_k omega_k xi_k^m, m = 0 .. 2n-1."""
    # (23) the rule must give the exact integral of xi^m
    return [
        sp.Eq(
            sp.Integral(XI**m, (XI, -1, 1)),
            sp.Add(*(w * p**m for p, w in zip(points, weights, strict=True))),
        )
        for m in range(2 * n)
    ]


def _ansatz(n: int) -> tuple[list[sp.Expr], list[sp.Expr]]:
    """Symmetric points (-s, 0, s) with equal outer weights, n of them."""
    if n == 1:
        return [sp.Integer(0)], [gauss_weight(1)]
    if n == 2:
        return [-S, S], [gauss_weight(1), gauss_weight(1)]
    return [-S, sp.Integer(0), S], [gauss_weight(1), gauss_weight(2), gauss_weight(1)]


def _reduced(equations: list[sp.Eq]) -> list[sp.Eq]:
    """The equations with the exact integral evaluated, trivial ones dropped."""
    done = [(e.lhs.doit(), sp.expand(e.rhs)) for e in equations]
    return [sp.Eq(lhs, rhs) for lhs, rhs in done if (lhs, rhs) != (0, 0)]


def _assignments(
    values: list[sp.Expr], symbol: Callable[[int], sp.Symbol]
) -> tuple[sp.Eq, ...]:
    """Equations symbol_k = value for every entry that is not already itself."""
    return tuple(sp.Eq(symbol(k), v) for k, v in enumerate(values, 1) if v != symbol(k))


def _first_missed(
    points: tuple[sp.Expr, ...], weights: tuple[sp.Expr, ...], n: int
) -> tuple[int, sp.Expr, sp.Expr]:
    """Smallest degree m the rule integrates wrongly: m, rule value, exact value."""
    for m in range(2 * n + 3):
        exact = sp.Integer(0) if m % 2 else sp.Rational(2, m + 1)
        rule = sp.simplify(sum(w * p**m for p, w in zip(points, weights, strict=True)))
        if rule != exact:
            return m, rule, exact
    raise QuadratureError(f"the {n}-point rule is exact beyond degree {2 * n + 2}")


def derive_gauss(points: int) -> Derivation:
    """The n-point Gauss rule from exactness up to degree 2n - 1."""
    n = points
    general = _exactness(
        n,
        [gauss_point(k) for k in range(1, n + 1)],
        [gauss_weight(k) for k in range(1, n + 1)],
    )
    pts, wts = _ansatz(n)
    reduced = _reduced(_exactness(n, pts, wts))
    unknowns = sorted({*sp.Add(*(e.rhs for e in reduced)).free_symbols}, key=str)
    solutions = sp.solve(reduced, unknowns, dict=True)
    if len(solutions) != 1:
        raise QuadratureError(
            f"the {n}-point exactness equations have {len(solutions)} solutions, not 1"
        )
    solution = solutions[0]
    xi_k = tuple(sp.nsimplify(sp.simplify(p.subs(solution))) for p in pts)
    omega_k = tuple(sp.simplify(w.subs(solution)) for w in wts)
    degree, missed, exact = _first_missed(xi_k, omega_k, n)
    steps = (
        Step(
            "Exactness equations",
            tuple(general),
            f"{2 * n} unknowns, so require every monomial up to degree "
            f"{2 * n - 1} to be integrated exactly.",
        ),
        Step(
            "Symmetric ansatz",
            _assignments(pts, gauss_point) + _assignments(wts, gauss_weight),
            "Points placed symmetrically about 0 with mirrored weights; the "
            "equations that follow have a solution.",
        ),
        Step(
            "Equations that remain",
            tuple(reduced),
            "The odd monomials give 0 = 0 and drop out.",
        ),
        Step(
            "Points and weights",
            tuple(sp.Eq(gauss_point(k), v) for k, v in enumerate(xi_k, 1))
            + tuple(sp.Eq(gauss_weight(k), v) for k, v in enumerate(omega_k, 1)),
        ),
        Step(
            f"The first monomial missed, degree {degree}",
            (
                sp.Eq(sp.Integral(XI**degree, (XI, -1, 1)), exact),
                sp.Eq(
                    sp.Add(
                        *(
                            gauss_weight(k) * gauss_point(k) ** degree
                            for k in range(1, n + 1)
                        )
                    ),
                    missed,
                ),
            ),
            f"The rule gives a different value, so it is exact up to degree "
            f"{degree - 1} only.",
        ),
    )
    return Derivation(
        topic=f"gauss-{n}",
        title=f"The {n}-point Gauss rule",
        steps=steps,
        result={
            "points": xi_k,
            "weights": omega_k,
            "first_missed_degree": degree,
            "missed_value": missed,
            "exact_value": exact,
        },
    )
