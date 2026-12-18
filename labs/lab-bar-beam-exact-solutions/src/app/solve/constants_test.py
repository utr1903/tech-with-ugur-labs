"""Checks for fixing the integration constants from the supports."""

from __future__ import annotations

import pytest
import sympy as sp

from app.errors import SolveError
from app.solve.constants import solve_constants
from app.solve.model import Condition
from app.symbols import CONSTANTS, L, X

C1, C2 = CONSTANTS[:2]


def test_two_conditions_fix_two_constants() -> None:
    # Property: u = C_1 x + C_2 with u(0) = 0 and u(L) = 1 gives C_1 = 1/L, C_2 = 0.
    fields = {"u": C1 * X + C2}
    conditions = (Condition("u", sp.S.Zero, sp.S.Zero), Condition("u", L, sp.S.One))
    assert solve_constants(fields, conditions, (C1, C2)) == {C1: 1 / L, C2: 0}


def test_missing_condition_is_named() -> None:
    # Property: one condition for two constants raises SolveError naming it.
    fields = {"u": C1 * X + C2}
    with pytest.raises(SolveError, match=r"u\(0\) = 0"):
        solve_constants(fields, (Condition("u", sp.S.Zero, sp.S.Zero),), (C1, C2))


def test_inconsistent_conditions_are_refused() -> None:
    # Property: u(0) = 0 and u(0) = 1 cannot both hold.
    fields = {"u": C1 * X + C2}
    conditions = (
        Condition("u", sp.S.Zero, sp.S.Zero),
        Condition("u", sp.S.Zero, sp.S.One),
    )
    with pytest.raises(SolveError):
        solve_constants(fields, conditions, (C1, C2))


def test_condition_on_a_missing_field_is_refused() -> None:
    # Property: a condition on a field the theory lacks raises SolveError.
    with pytest.raises(SolveError, match="phi"):
        solve_constants({"u": C1}, (Condition("phi", sp.S.Zero, sp.S.Zero),), (C1,))


def test_a_solver_failure_becomes_a_solve_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: an exception raised inside sp.solve is re-raised as SolveError.
    def broken(*_args: object, **_kwargs: object) -> None:
        raise NotImplementedError("no solver")

    monkeypatch.setattr(sp, "solve", broken)
    with pytest.raises(SolveError, match="no solver") as info:
        solve_constants({"u": C1}, (Condition("u", sp.S.Zero, sp.S.Zero),), (C1,))
    assert isinstance(info.value.__cause__, NotImplementedError)
