"""Checks for both beams solved by direct integration."""

from __future__ import annotations

import pytest
import sympy as sp

from app.errors import SolveError
from app.logging_setup import Logger
from app.solve.beam_solver import solve_beam
from app.solve.model import Condition
from app.symbols import EI, KGA, L, P, X

ZERO = sp.S.Zero
CANTILEVER_TIP = (
    Condition("w", ZERO, ZERO),
    Condition("phi", ZERO, ZERO),
    Condition("M", L, ZERO),
    Condition("V", L, P),
)
SIMPLY_SUPPORTED = (
    Condition("w", ZERO, ZERO),
    Condition("M", ZERO, ZERO),
    Condition("w", L, ZERO),
    Condition("M", L, ZERO),
)
MIDSPAN = P * sp.SingularityFunction(X, L / 2, -1)


def test_cantilever_tip_force_euler_bernoulli(log: Logger) -> None:
    # Property: w(L) = P L^3 / 3EI.
    s = solve_beam(
        case="t",
        theory="euler-bernoulli",
        load=ZERO,
        conditions=CANTILEVER_TIP,
        log=log,
    )
    assert sp.simplify(s.fields["w"].subs(X, L) - P * L**3 / (3 * EI)) == 0
    assert s.fields["V"] == P


def test_cantilever_tip_force_timoshenko(log: Logger) -> None:
    # Property: w(L) = P L^3 / 3EI + P L / kGA.
    s = solve_beam(
        case="t", theory="timoshenko", load=ZERO, conditions=CANTILEVER_TIP, log=log
    )
    expected = P * L**3 / (3 * EI) + P * L / KGA
    assert sp.simplify(s.fields["w"].subs(X, L) - expected) == 0


def test_midspan_force_keeps_macaulay_brackets(log: Logger) -> None:
    # Property: w(L/2) = P L^3 / 48EI and w still holds a bracket.
    s = solve_beam(
        case="m",
        theory="euler-bernoulli",
        load=MIDSPAN,
        conditions=SIMPLY_SUPPORTED,
        log=log,
    )
    assert s.fields["w"].has(sp.SingularityFunction)
    assert sp.simplify(s.fields["w"].subs(X, L / 2) - P * L**3 / (48 * EI)) == 0


def test_missing_support_is_named(log: Logger) -> None:
    # Property: a beam with three conditions raises SolveError.
    with pytest.raises(SolveError, match=r"3 conditions"):
        solve_beam(
            case="x",
            theory="euler-bernoulli",
            load=ZERO,
            conditions=CANTILEVER_TIP[:3],
            log=log,
        )


def test_unknown_theory_is_refused(log: Logger) -> None:
    # Property: a theory name other than the two beam theories raises SolveError.
    with pytest.raises(SolveError, match="unknown beam theory"):
        solve_beam(
            case="x", theory="bar", load=ZERO, conditions=CANTILEVER_TIP, log=log
        )


def test_steps_are_recorded_in_hand_order(log: Logger) -> None:
    # Property: titles run load, V, M, phi, w, boundary, constants, result.
    s = solve_beam(
        case="t", theory="timoshenko", load=ZERO, conditions=CANTILEVER_TIP, log=log
    )
    keywords = (
        "load",
        "shear force",
        "bending moment",
        "rotation",
        "deflection",
        "boundary",
        "constants",
        "fields",
    )
    assert len(s.steps) == len(keywords)
    for step, word in zip(s.steps, keywords, strict=True):
        assert word in step.title
    assert len(s.steps[5].equations) == 4
