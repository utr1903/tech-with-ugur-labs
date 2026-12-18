"""Checks for the relation and theory containers and the residual check."""

from __future__ import annotations

import pytest
import sympy as sp

from app.errors import TheoryError
from app.symbols import EI, L, Q, W, X
from app.theory import euler_bernoulli
from app.theory.model import Relation, Theory, residuals


def test_relation_and_theory_are_frozen_values() -> None:
    # Property: frozen dataclasses are hashable, so a theory is a value.
    relation = Relation("equilibrium", "(1)", sp.Eq(Q, Q))
    theory = Theory("t", (W,), (relation,), (relation.equation,))
    assert hash(theory) == hash(Theory("t", (W,), (relation,), (relation.equation,)))


def test_residuals_vanish_for_a_known_solution() -> None:
    # Property: w = q x^2 (6L^2 - 4Lx + x^2) / 24EI solves (EI w'')'' = q.
    w = Q * X**2 * (6 * L**2 - 4 * L * X + X**2) / (24 * EI)
    result = residuals(euler_bernoulli.theory(Q), {"w": w})
    assert result == (0,)


def test_residuals_name_a_missing_field() -> None:
    # Property: a missing field raises a named error that lists what was given.
    with pytest.raises(TheoryError, match=r"needs the field 'w'.*\['u'\]"):
        residuals(euler_bernoulli.theory(Q), {"u": Q})


def test_residuals_catch_a_wrong_solution() -> None:
    # Property: twice that deflection leaves the residual q, not 0.
    w = 2 * Q * X**2 * (6 * L**2 - 4 * L * X + X**2) / (24 * EI)
    result = residuals(euler_bernoulli.theory(Q), {"w": w})
    assert sp.simplify(result[0] - Q) == 0
