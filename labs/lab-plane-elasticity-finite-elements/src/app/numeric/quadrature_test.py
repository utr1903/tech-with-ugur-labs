"""Checks for the Gauss rules on the line, the square and the triangle."""

from __future__ import annotations

import math

import pytest

from app.errors import QuadratureError
from app.numeric.quadrature import (
    LINE_RULES,
    AreaRule,
    GaussRule,
    claimed_degree,
    square_rule,
)
from app.numeric.triangle_rules import TRIANGLE_RULES, collapsed_triangle_rule

TOL = 1e-13
MISS = 1e-6


def _line_exact(p: int) -> float:
    return 0.0 if p % 2 else 2 / (p + 1)


def _triangle_exact(p1: int, p2: int) -> float:
    return math.factorial(p1) * math.factorial(p2) / math.factorial(p1 + p2 + 2)


def _area(rule: AreaRule, p1: int, p2: int) -> float:
    return sum(
        w * x**p1 * y**p2 for (x, y), w in zip(rule.points, rule.weights, strict=True)
    )


def _line(rule: GaussRule, p: int) -> float:
    return sum(w * x**p for x, w in zip(rule.points, rule.weights, strict=True))


def _monomials(degree: int) -> list[tuple[int, int]]:
    return [(p1, degree - p1) for p1 in range(degree + 1)]


def _triangle_rules() -> dict[str, AreaRule]:
    rules = {"triangle-1": TRIANGLE_RULES[1], "triangle-3": TRIANGLE_RULES[3]}
    for n in range(1, 5):
        rules[f"collapsed-{n}"] = collapsed_triangle_rule(n)
    return rules


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_line_rules_exact_to_claimed_degree_and_miss_next(n: int) -> None:
    # Property: the n-point rule integrates x^p to 1e-13 up to 2n - 1, misses x^2n.
    rule = LINE_RULES[n]
    degree = claimed_degree(f"line-{n}")
    assert degree == 2 * n - 1
    for p in range(degree + 1):
        assert abs(_line(rule, p) - _line_exact(p)) < TOL
    assert abs(_line(rule, degree + 1) - _line_exact(degree + 1)) > MISS


@pytest.mark.parametrize("name", sorted(_triangle_rules()))
def test_triangle_rules_exact_to_claimed_degree_and_miss_next(name: str) -> None:
    # Property: exact to 1e-13 for every monomial up to the claimed degree, and
    # some monomial one degree higher is off by more than 1e-6.
    rule = _triangle_rules()[name]
    degree = claimed_degree(name)
    for total in range(degree + 1):
        for p1, p2 in _monomials(total):
            assert abs(_area(rule, p1, p2) - _triangle_exact(p1, p2)) < TOL
    misses = [
        abs(_area(rule, p1, p2) - _triangle_exact(p1, p2))
        for p1, p2 in _monomials(degree + 1)
    ]
    assert max(misses) > MISS


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_square_rules_exact_to_claimed_degree_and_miss_next(n: int) -> None:
    # Property: exact for total degree 2n - 1 and per variable up to 2n - 1;
    # xi1^2n is missed.
    rule = square_rule(n)
    degree = claimed_degree(f"square-{n}")

    def exact(p1: int, p2: int) -> float:
        return _line_exact(p1) * _line_exact(p2)

    for total in range(degree + 1):
        for p1, p2 in _monomials(total):
            assert abs(_area(rule, p1, p2) - exact(p1, p2)) < TOL
    assert abs(_area(rule, degree, degree) - exact(degree, degree)) < TOL
    assert abs(_area(rule, degree + 1, 0) - exact(degree + 1, 0)) > MISS


def test_claimed_degrees_named_by_the_brief() -> None:
    # Property: the degrees the lecture quotes.
    assert claimed_degree("triangle-1") == 1
    assert claimed_degree("triangle-3") == 2
    assert claimed_degree("collapsed-4") == 6
    assert claimed_degree("square-2") == 3


def test_unknown_names_and_sizes_refused() -> None:
    # Property: unknown rule names and point counts raise QuadratureError.
    for name in (
        "triangle-2",
        "cube-3",
        "square",
        "line-x",
        "line-0",
        "square-0",
        "collapsed-0",
    ):
        with pytest.raises(QuadratureError):
            claimed_degree(name)
    with pytest.raises(QuadratureError):
        square_rule(5)
    with pytest.raises(QuadratureError):
        collapsed_triangle_rule(0)


def test_weights_sum_to_the_area() -> None:
    # Property: square weights sum to 4, triangle weights to 1/2.
    assert abs(sum(square_rule(3).weights) - 4) < TOL
    assert abs(sum(collapsed_triangle_rule(3).weights) - 0.5) < TOL
