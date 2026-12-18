"""Tests for the expression printer."""

from __future__ import annotations

import ast
import math

import pytest
import sympy as sp

from app.cases.catalogue import case_named, solve_case
from app.errors import ExportError
from app.key.printer import expression_source, parameter_names
from app.logging_setup import Logger
from app.symbols import ALPHA, EA0, EI, KGA, L, P, X


def _evaluate(source: str, **values: float) -> float:
    """Evaluates printed source with `math` and the given names only."""
    return float(eval(source, {"math": math}, values))


def test_a_polynomial_prints_as_the_value_it_has() -> None:
    # Property: the printed source gives the lambdified number.
    expr = P * X**2 * (3 * L - X) / (6 * EI)
    values = {"P": 3.0, "L": 2.0, "EI": 5.0, "x": 1.5}
    expected = sp.lambdify((P, L, EI, X), expr)(3.0, 2.0, 5.0, 1.5)
    assert _evaluate(expression_source(expr), **values) == pytest.approx(expected)


@pytest.mark.parametrize("fraction", [0.25, 0.5, 0.75])
def test_a_macaulay_bracket_switches_at_its_point(fraction: float, log: Logger) -> None:
    # Property: the printed bracket expression equals the symbolic one,
    # including the right-hand value of V at x = L/2.
    solution = solve_case(
        case_named("beam-simple-midspan-force"), "timoshenko", log=log
    )
    for field, expr in solution.fields.items():
        values = {"P": 3.0, "L": 2.0, "EI": 5.0, "kGA": 7.0, "x": 2.0 * fraction}
        symbols = {P: 3.0, L: 2.0, EI: 5.0, KGA: 7.0, X: 2.0 * fraction}
        expected = float(expr.subs(symbols))
        got = _evaluate(expression_source(expr), **values)
        assert got == pytest.approx(expected), field


def test_the_taper_uses_math_log() -> None:
    # Property: a logarithm prints as math.log, not as a SymPy name.
    expr = -L * P * sp.log(1 - ALPHA * X / L) / (EA0 * ALPHA)
    assert "math.log" in expression_source(expr)


def test_only_parameters_x_and_math_appear(log: Logger) -> None:
    # Property: every name in the printed source is a parameter, x or math.
    solution = solve_case(
        case_named("beam-simple-midspan-force"), "timoshenko", log=log
    )
    for expr in solution.fields.values():
        source = expression_source(expr)
        names = {n.id for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Name)}
        assert names <= {"x", "math", *parameter_names(expr)}
        assert "sympy" not in source


def test_parameters_are_sorted_in_key_spelling() -> None:
    # Property: kappa GA is spelled kGA and sorts case-blind.
    assert parameter_names(P * L / (EI * KGA) * X) == ("EI", "kGA", "L", "P")


def test_an_unnamed_symbol_is_refused() -> None:
    # Property: a symbol the key cannot spell fails loudly.
    with pytest.raises(ExportError, match="stranger"):
        parameter_names(sp.Symbol("stranger") * X)
