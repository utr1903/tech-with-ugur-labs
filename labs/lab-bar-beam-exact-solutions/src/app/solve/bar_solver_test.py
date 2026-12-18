"""Checks for the bar solved by direct integration."""

from __future__ import annotations

import sympy as sp

from app.logging_setup import Logger
from app.solve.bar_solver import solve_bar
from app.solve.model import Condition
from app.symbols import ALPHA, EA, EA0, Q0, L, P, Q, X

ZERO = sp.S.Zero


def test_taper_is_real_and_logarithmic(log: Logger) -> None:
    # Property: u = -(P L / (EA_0 alpha)) ln(1 - alpha x / L); no sp.I anywhere.
    s = solve_bar(
        case="t",
        load=ZERO,
        stiffness=EA0 * (1 - ALPHA * X / L),
        conditions=(Condition("u", ZERO, ZERO), Condition("N", L, P)),
        log=log,
    )
    expected = -(P * L / (EA0 * ALPHA)) * sp.log(1 - ALPHA * X / L)
    assert sp.simplify(s.fields["u"] - expected) == 0
    assert not any(f.has(sp.I) for f in s.fields.values())


def test_fixed_fixed_ramp_reactions(log: Logger) -> None:
    # Property: N(0) = q0 L / 6 and N(L) = -q0 L / 3 for the ramp load.
    s = solve_bar(
        case="r",
        load=Q0 * X / L,
        stiffness=EA,
        conditions=(Condition("u", ZERO, ZERO), Condition("u", L, ZERO)),
        log=log,
    )
    assert sp.simplify(s.fields["N"].subs(X, 0) - Q0 * L / 6) == 0
    assert sp.simplify(s.fields["N"].subs(X, L) + Q0 * L / 3) == 0


def test_bar_steps_are_recorded_in_hand_order(log: Logger) -> None:
    # Property: titles run load -> N -> u -> boundary -> constants -> result.
    s = solve_bar(
        case="s",
        load=ZERO,
        stiffness=EA,
        conditions=(Condition("u", ZERO, ZERO), Condition("N", L, P)),
        log=log,
    )
    keywords = (
        "load",
        "normal force",
        "displacement",
        "boundary",
        "constants",
        "fields",
    )
    assert len(s.steps) == len(keywords)
    for step, word in zip(s.steps, keywords, strict=True):
        assert word in step.title
    assert s.theory == "bar"
    assert len(s.steps[3].equations) == 2


def test_taper_with_uniform_load_is_real_and_solves_the_equation(log: Logger) -> None:
    # Property: u is real, satisfies (EA u')' + q = 0, u(0) = 0 and N(L) = P.
    stiffness = EA0 * (1 - ALPHA * X / L)
    s = solve_bar(
        case="t",
        load=Q,
        stiffness=stiffness,
        conditions=(Condition("u", ZERO, ZERO), Condition("N", L, P)),
        log=log,
    )
    u = s.fields["u"]
    assert not u.has(sp.I)
    assert sp.simplify(sp.diff(stiffness * sp.diff(u, X), X) + Q) == 0
    assert sp.simplify(u.subs(X, 0)) == 0
    assert sp.simplify(s.fields["N"].subs(X, L) - P) == 0


def test_fixed_fixed_taper_with_uniform_load_is_real(log: Logger) -> None:
    # Property: the fixed-fixed taper under q has real fields that fit both ends.
    stiffness = EA0 * (1 - ALPHA * X / L)
    s = solve_bar(
        case="t",
        load=Q,
        stiffness=stiffness,
        conditions=(Condition("u", ZERO, ZERO), Condition("u", L, ZERO)),
        log=log,
    )
    u = s.fields["u"]
    assert not any(f.has(sp.I) for f in s.fields.values())
    assert sp.simplify(sp.diff(stiffness * sp.diff(u, X), X) + Q) == 0
    assert sp.simplify(u.subs(X, L)) == 0
