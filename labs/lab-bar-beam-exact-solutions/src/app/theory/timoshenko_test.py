"""Checks for the Timoshenko theory: equations (10) to (13)."""

from __future__ import annotations

import sympy as sp

from app.symbols import EI, KGA, MF, PHI, VF, Q, W, X
from app.theory import timoshenko


def test_timoshenko_governing_equations() -> None:
    # Property: (kGA (w' - phi))' + q = 0 and (EI phi')' + kGA (w' - phi) = 0.
    force, moment = timoshenko.theory(Q).governing
    shear = KGA * (sp.diff(W, X) - PHI)
    assert sp.simplify(force.lhs - force.rhs - (sp.diff(shear, X) + Q)) == 0
    assert sp.simplify(moment.lhs - moment.rhs - (EI * sp.diff(PHI, X, 2) + shear)) == 0


def test_timoshenko_governing_has_only_the_unknowns() -> None:
    # Property: V and M are eliminated; only w and phi remain as functions.
    for g in timoshenko.theory(Q).governing:
        assert g.atoms(sp.Function) <= {W, PHI}
        assert not g.has(VF, MF)


def test_timoshenko_reduces_to_euler_bernoulli() -> None:
    # Property: with phi = w' eliminated the two equations give EI w'''' = q.
    force, moment = timoshenko.theory(Q).governing
    combined = sp.diff(moment.lhs - moment.rhs, X) - (force.lhs - force.rhs)
    reduced = combined.subs(PHI, sp.diff(W, X)).doit()
    assert sp.simplify(reduced - (EI * sp.diff(W, X, 4) - Q)) == 0


def test_timoshenko_relations_are_numbered() -> None:
    # Property: equilibrium (5), (6) is shared; section forces are (10), (11).
    t = timoshenko.theory(Q)
    assert t.name == "timoshenko"
    assert t.unknowns == (W, PHI)
    assert [r.number for r in t.relations] == ["(5)", "(6)", "(10)", "(11)"]


def test_timoshenko_relations_read_as_in_the_readme() -> None:
    # Property: every stored relation is its README equation, sign for sign.
    expected = [
        ("equilibrium", "(5)", sp.Eq(sp.diff(VF, X), -Q)),
        ("equilibrium", "(6)", sp.Eq(sp.diff(MF, X), VF)),
        ("section force", "(10)", sp.Eq(MF, -EI * sp.diff(PHI, X))),
        ("section force", "(11)", sp.Eq(VF, KGA * (sp.diff(W, X) - PHI))),
    ]
    theory = timoshenko.theory(Q)
    assert [(r.kind, r.number, r.equation) for r in theory.relations] == expected
