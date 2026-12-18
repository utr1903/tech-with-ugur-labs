"""Checks for both beams solved by direct integration."""

from __future__ import annotations

import pytest
import sympy as sp

from app.errors import SolveError
from app.logging_setup import Logger
from app.solve.beam_solver import solve_beam
from app.solve.model import Condition
from app.symbols import CONSTANTS, EI, GAMMA, KGA, VF, L, P, X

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


def _rhs_matches(step_equation: sp.Eq, expected: sp.Expr) -> bool:
    """True when the right-hand side of a recorded equation equals expected."""
    return bool(sp.simplify(step_equation.rhs - expected) == 0)


def test_steps_are_recorded_in_hand_order(log: Logger) -> None:
    # Property: titles run load, V, M, phi, strain (Timoshenko only), w, ...
    common = ("load", "shear force", "bending moment", "rotation")
    tail = ("deflection", "boundary", "constants", "fields")
    for theory, keywords in (
        ("euler-bernoulli", (*common, *tail)),
        ("timoshenko", (*common, "shear strain", *tail)),
    ):
        s = solve_beam(
            case="t", theory=theory, load=ZERO, conditions=CANTILEVER_TIP, log=log
        )
        assert len(s.steps) == len(keywords)
        for step, word in zip(s.steps, keywords, strict=True):
            assert word in step.title
        assert len(s.steps[-3].equations) == 4


def test_timoshenko_records_the_shear_strain(log: Logger) -> None:
    # Property: the strain step reads gamma = V / kGA, before w is integrated.
    s = solve_beam(
        case="t", theory="timoshenko", load=ZERO, conditions=CANTILEVER_TIP, log=log
    )
    assert s.steps[4].equations == (sp.Eq(GAMMA, VF / KGA),)


def test_recorded_equations_hold_the_hand_derivation(log: Logger) -> None:
    # Property: each step of the Euler-Bernoulli cantilever shows its own integral.
    c1, c2, c3, c4 = CONSTANTS
    s = solve_beam(
        case="t",
        theory="euler-bernoulli",
        load=ZERO,
        conditions=CANTILEVER_TIP,
        log=log,
    )
    shear, moment, rotation, deflection, boundary, solved, final = (
        st.equations for st in s.steps[1:]
    )
    assert shear[0].rhs == c1
    assert _rhs_matches(moment[0], c1 * X + c2)
    assert _rhs_matches(rotation[0], -(c1 * X**2 / 2 + c2 * X) / EI + c3)
    assert _rhs_matches(
        deflection[0], -(c1 * X**3 / 6 + c2 * X**2 / 2) / EI + c3 * X + c4
    )
    # the four conditions w(0) = 0, phi(0) = 0, M(L) = 0, V(L) = P
    assert [_rhs_matches(b, b.rhs) for b in boundary] == [True] * 4
    assert [b.rhs for b in boundary] == [0, 0, 0, P]
    assert _rhs_matches(sp.Eq(0, boundary[0].lhs), c4)
    assert _rhs_matches(sp.Eq(0, boundary[1].lhs), c3)
    assert _rhs_matches(sp.Eq(0, boundary[2].lhs), c1 * L + c2)
    assert boundary[3].lhs == c1
    assert {e.lhs: e.rhs for e in solved} == {c1: P, c2: -P * L, c3: 0, c4: 0}
    assert len(final) == 4


def test_final_fields_hold_every_field(log: Logger) -> None:
    # Property: phi = P x (2L - x) / 2EI and M = P (x - L), not only w(L) and V.
    s = solve_beam(
        case="t",
        theory="euler-bernoulli",
        load=ZERO,
        conditions=CANTILEVER_TIP,
        log=log,
    )
    assert sp.simplify(s.fields["phi"] - P * X * (2 * L - X) / (2 * EI)) == 0
    assert sp.simplify(s.fields["M"] - P * (X - L)) == 0
    expected_w = P * X**2 * (3 * L - X) / (6 * EI)
    assert sp.simplify(s.fields["w"] - expected_w) == 0
