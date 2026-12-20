"""Checks for the Gauss rules and the choice of rule."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from app.cases import CASES
from app.errors import QuadratureError
from app.numeric.poly import Poly
from app.numeric.quadrature import (
    RULES,
    integrate,
    load_degree,
    points_needed,
    rule_for,
    stiffness_degree,
)


@pytest.mark.parametrize(
    ("order", "case", "points"),
    [
        (1, "bar-tip-force", 1),
        (1, "bar-own-weight", 1),
        (1, "bar-fixed-fixed-ramp", 2),
        (1, "bar-taper-tip-force", 1),
        (2, "bar-tip-force", 2),
        (2, "bar-own-weight", 2),
        (2, "bar-fixed-fixed-ramp", 2),
        (2, "bar-taper-tip-force", 2),
    ],
)
def test_rule_choice_table(order: int, case: str, points: int) -> None:
    # Property: the smallest exact rule of each (order, case) has this many points.
    c = CASES[case]
    assert len(rule_for(order, c.stiffness, c.load).points) == points


def test_points_needed_above_three_refused() -> None:
    # Property: degree 6 needs 4 points, which the lab does not have.
    with pytest.raises(QuadratureError):
        points_needed(6)


def test_points_needed_values() -> None:
    # Property: n = ceil((degree + 1)/2), at least 1.
    assert [points_needed(d) for d in range(6)] == [1, 1, 2, 2, 3, 3]


def _power(k: int) -> Callable[[float], float]:
    """The function xi -> xi^k."""
    return lambda xi: xi**k


@pytest.mark.parametrize("n", [1, 2, 3])
def test_rule_is_exact_up_to_degree_2n_minus_1(n: int) -> None:
    # Property: x^k integrates exactly for k <= 2n - 1 and not for k = 2n.
    rule = RULES[n]
    for k in range(2 * n):
        exact = 2 / (k + 1) if k % 2 == 0 else 0.0
        assert integrate(rule, _power(k)) == pytest.approx(exact, abs=1e-14)
    assert integrate(rule, lambda xi: xi ** (2 * n)) != pytest.approx(
        2 / (2 * n + 1), abs=1e-6
    )


def test_degrees_of_the_integrands() -> None:
    # Property: stiffness degree = deg EA + 2(p-1); load degree = deg q + p.
    assert stiffness_degree(2, Poly((1.0, 2.0))) == 3
    assert load_degree(2, Poly((1.0, 2.0))) == 3
