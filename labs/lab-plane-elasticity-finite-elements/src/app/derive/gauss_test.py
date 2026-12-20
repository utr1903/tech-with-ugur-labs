"""Tests of the Gauss rules derived from exactness conditions."""

from __future__ import annotations

import pytest
import sympy as sp

from app.derive.gauss import derive_gauss_line
from app.derive.gauss_area import derive_gauss_square, derive_gauss_triangle
from app.errors import QuadratureError


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_line_rule_is_exact_to_2n_minus_1(n: int) -> None:
    # Property: the n-point rule's weights sum to 2 and it first misses degree 2n.
    result = derive_gauss_line(n).result
    assert sp.simplify(sum(result["weights"]) - 2) == 0
    assert result["first_missed_degree"] == 2 * n
    assert list(result["points"]) == sorted(result["points"], key=float)


def test_four_point_rule_is_the_known_one() -> None:
    # Property: the 4-point inner point is sqrt(3/7 - 2/7 sqrt(6/5)).
    points = derive_gauss_line(4).result["points"]
    inner = sp.sqrt(sp.Rational(3, 7) - sp.Rational(2, 7) * sp.sqrt(sp.Rational(6, 5)))
    assert sp.simplify(points[2] - inner) == 0


def test_line_rule_refuses_five_points() -> None:
    # Property: a point count the lab does not derive is a QuadratureError.
    with pytest.raises(QuadratureError):
        derive_gauss_line(5)


def test_three_point_triangle_has_two_solutions() -> None:
    # Property: the symmetric ansatz gives a = 1/6 and a = 1/2; the lab's
    # rule (a = 1/6) is exact to degree 2 and misses degree 3.
    result = derive_gauss_triangle(3).result
    assert set(result["solutions"]) == {sp.Rational(1, 6), sp.Rational(1, 2)}
    assert result["first_missed_degree"] == 3
    assert result["weights"] == (sp.Rational(1, 6),) * 3


def test_one_point_triangle_is_the_centroid() -> None:
    # Property: the 1-point rule is the centroid with weight 1/2, misses degree 2.
    result = derive_gauss_triangle(1).result
    assert result["points"] == ((sp.Rational(1, 3), sp.Rational(1, 3)),)
    assert result["weights"] == (sp.Rational(1, 2),)
    assert result["first_missed_degree"] == 2


def test_square_rule_is_exact_per_variable() -> None:
    # Property: the n x n rule is exact for xi_1^p1 xi_2^p2 with p1, p2 <= 2n - 1
    # and misses p1 = 2n; it has n^2 points with weights summing to 4.
    result = derive_gauss_square().result
    for n, (points, weights) in result["rules"].items():
        assert len(points) == n * n
        assert sp.simplify(sum(weights) - 4) == 0
    assert result["exact_per_variable"] == {1: 1, 2: 3, 3: 5, 4: 7}


def test_four_point_rule_prints_the_textbook_form() -> None:
    # Property: sqrt(3/7 -+ (2/7) sqrt(6/5)) and (18 +- sqrt(30))/36 minus the
    # solved points and weights simplify to 0.
    result = derive_gauss_line(4).result
    assert result["textbook_residual"]
    assert all(r == 0 for r in result["textbook_residual"])
