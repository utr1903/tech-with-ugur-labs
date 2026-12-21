"""Lecture: Gauss rules on the line: points and weights from exactness, up to 4.

Part 2's derivation (23), extended by one point: an n-point rule has
2n unknowns, and asking it to integrate xi^m exactly for m = 0 .. 2n - 1
gives 2n equations. Symmetric points about 0 with mirrored weights
leave only the even equations.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache

import sympy as sp

from app.derive.element_symbols import XI, line_point, line_weight
from app.derive.model import Derivation, Step
from app.errors import QuadratureError

POINTS = (1, 2, 3, 4)
type Rule = tuple[tuple[sp.Expr, ...], tuple[sp.Expr, ...]]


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
    """xi^(k) = -xi^(n+1-k), omega^(k) = omega^(n+1-k): the right half unknown.

    The unknown points are positive; with an odd n the middle one is 0.
    """
    points: list[sp.Expr] = []
    weights: list[sp.Expr] = []
    for k in range(1, n + 1):
        mirror = n + 1 - k
        if k == mirror:
            points.append(sp.S.Zero)
        else:
            right = line_point(max(k, mirror), positive=True)
            points.append(right if k > mirror else -right)
        weights.append(line_weight(max(k, mirror)))
    return points, weights


def _reduced(equations: list[sp.Eq]) -> list[sp.Eq]:
    """The equations with the exact integral evaluated, trivial ones dropped."""
    done = [(e.lhs.doit(), sp.expand(e.rhs)) for e in equations]
    return [sp.Eq(lhs, rhs) for lhs, rhs in done if (lhs, rhs) != (0, 0)]


def _assignments(
    values: list[sp.Expr], symbol: Callable[[int], sp.Symbol]
) -> tuple[sp.Eq, ...]:
    """Equations symbol_k = value for every entry that is not already itself."""
    return tuple(
        sp.Eq(symbol(k), v) for k, v in enumerate(values, 1) if str(v) != str(symbol(k))
    )


def _first_missed(rule: Rule, n: int) -> tuple[int, sp.Expr, sp.Expr]:
    """Smallest degree m the rule integrates wrongly: m, rule value, exact value."""
    points, weights = rule
    for m in range(2 * n + 3):
        exact = sp.S.Zero if m % 2 else sp.Rational(2, m + 1)
        value = sp.simplify(sum(w * p**m for p, w in zip(points, weights, strict=True)))
        if sp.simplify(value - exact) != 0:
            return m, value, exact
    raise QuadratureError(f"the {n}-point rule is exact beyond degree {2 * n + 2}")


@cache
def _solve(n: int) -> tuple[Rule, list[dict[sp.Symbol, sp.Expr]]]:
    """The rule of the symmetric ansatz, and every solution of its equations."""
    pts, wts = _ansatz(n)
    reduced = _reduced(_exactness(n, pts, wts))
    unknowns = sorted({*sp.Add(*(e.rhs for e in reduced)).free_symbols}, key=str)
    solutions = sp.solve(reduced, unknowns, dict=True)
    # with two point pairs, the names run left to right: xi^(3) < xi^(4)
    inner, outer = line_point(3, positive=True), line_point(4, positive=True)
    chosen = [s for s in solutions if n < 4 or (s[inner] < s[outer]) is sp.true]
    if len(chosen) != 1:
        raise QuadratureError(f"the {n}-point equations have {len(chosen)} solutions")
    points = tuple(sp.radsimp(sp.sqrtdenest(p.subs(chosen[0]))) for p in pts)
    weights = tuple(sp.radsimp(w.subs(chosen[0])) for w in wts)
    return (points, weights), solutions


def _textbook(rule: Rule) -> tuple[tuple[sp.Eq, ...], tuple[sp.Expr, ...]]:
    """The 4-point values in the textbook form, each equal to the solved one."""
    with sp.evaluate(False):
        root = sp.Mul(sp.Rational(2, 7), sp.sqrt(sp.Rational(6, 5)))
        forms = (
            sp.sqrt(sp.Add(sp.Rational(3, 7), sp.Mul(-1, root))),
            sp.sqrt(sp.Add(sp.Rational(3, 7), root)),
            sp.Mul(sp.Add(18, sp.sqrt(30)), sp.Pow(36, -1)),
            sp.Mul(sp.Add(18, sp.Mul(-1, sp.sqrt(30))), sp.Pow(36, -1)),
        )
    solved = (rule[0][2], rule[0][3], rule[1][2], rule[1][3])
    names = (line_point(3), line_point(4), line_weight(3), line_weight(4))
    equations = tuple(
        sp.Eq(name, sp.Eq(form, value, evaluate=False), evaluate=False)
        for name, form, value in zip(names, forms, solved, strict=True)
    )
    residuals = tuple(
        sp.simplify(form.doit() - value)
        for form, value in zip(forms, solved, strict=True)
    )
    return equations, residuals


def line_rule_exact(n: int) -> Rule:
    """Points and weights of the n-point rule, exact, n = 1 to 4."""
    if n not in POINTS:
        raise QuadratureError(f"the lab derives line rules of 1 to 4 points, not {n}")
    return _solve(n)[0]


def derive_gauss_line(points: int) -> Derivation:
    """The n-point Gauss rule from exactness up to degree 2n - 1."""
    n = points
    rule = line_rule_exact(n)
    pts, wts = _ansatz(n)
    general = _exactness(
        n,
        [line_point(k) for k in range(1, n + 1)],
        [line_weight(k) for k in range(1, n + 1)],
    )
    degree, missed, exact = _first_missed(rule, n)
    solutions = _solve(n)[1]
    steps = (
        Step(
            "Exactness equations (23)",
            tuple(general),
            f"{2 * n} unknowns, so every monomial up to degree {2 * n - 1} must "
            "be integrated exactly.",
        ),
        Step(
            "Symmetric ansatz",
            _assignments(pts, line_point) + _assignments(wts, line_weight),
            "Points placed symmetrically about 0 with mirrored weights.",
        ),
        Step(
            "Equations that remain",
            tuple(_reduced(_exactness(n, pts, wts))),
            "The odd monomials give 0 = 0 and drop out; "
            + (
                "one solution."
                if len(solutions) == 1
                else f"{len(solutions)} solutions, the same rule with the point "
                "names swapped."
            ),
        ),
        Step(
            "Points and weights",
            tuple(sp.Eq(line_point(k), v) for k, v in enumerate(rule[0], 1))
            + tuple(sp.Eq(line_weight(k), v) for k, v in enumerate(rule[1], 1)),
            "Left to right on [-1, 1].",
        ),
        *(
            (
                Step(
                    "In the textbook form",
                    _textbook(rule)[0],
                    "sqrt(3/7 -+ (2/7) sqrt(6/5)) and (18 +- sqrt(30))/36: the same "
                    "numbers as solved.",
                ),
            )
            if n == 4
            else ()
        ),
        Step(
            f"The first monomial missed, degree {degree}",
            (
                sp.Eq(sp.Integral(XI**degree, (XI, -1, 1)), exact),
                sp.Eq(
                    sp.Add(
                        *(
                            line_weight(k) * line_point(k) ** degree
                            for k in range(1, n + 1)
                        )
                    ),
                    missed,
                ),
            ),
            f"The rule gives a different value: exact up to degree {degree - 1}.",
        ),
    )
    return Derivation(
        topic=f"gauss-{n}",
        title=f"The {n}-point Gauss rule",
        steps=steps,
        result={
            "points": rule[0],
            "weights": rule[1],
            "first_missed_degree": degree,
            "missed_value": missed,
            "exact_value": exact,
            "textbook_residual": _textbook(rule)[1] if n == 4 else (),
        },
    )
