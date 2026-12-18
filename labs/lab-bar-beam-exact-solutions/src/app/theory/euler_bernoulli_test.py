"""Checks for the Euler-Bernoulli theory: equations (5) to (9)."""

from __future__ import annotations

import sympy as sp

from app.symbols import EI, EPS, MF, VF, Q, W, X, Z
from app.theory import euler_bernoulli


def test_euler_bernoulli_governing_equation() -> None:
    # Property: (EI w'')'' = q.
    g = euler_bernoulli.theory(Q).governing[0]
    assert sp.simplify(g.lhs - g.rhs - (EI * sp.diff(W, X, 4) - Q)) == 0


def test_euler_bernoulli_governing_has_only_the_unknown() -> None:
    # Property: V and M are eliminated; only w remains as a function.
    g = euler_bernoulli.theory(Q).governing[0]
    assert g.atoms(sp.Function) == {W}
    assert not g.has(VF, MF)


def test_euler_bernoulli_relations_are_numbered_five_to_eight() -> None:
    # Property: the relations carry the README equation numbers.
    t = euler_bernoulli.theory(Q)
    assert t.name == "euler-bernoulli"
    assert t.unknowns == (W,)
    assert [r.number for r in t.relations] == ["(5)", "(6)", "(7)", "(8)"]


def test_euler_bernoulli_relations_read_as_in_the_readme() -> None:
    # Property: every stored relation is its README equation, sign for sign.
    expected = [
        ("equilibrium", "(5)", sp.Eq(sp.diff(VF, X), -Q)),
        ("equilibrium", "(6)", sp.Eq(sp.diff(MF, X), VF)),
        ("kinematics", "(7)", sp.Eq(EPS, -Z * sp.diff(W, X, 2))),
        ("section force", "(8)", sp.Eq(MF, -EI * sp.diff(W, X, 2))),
    ]
    theory = euler_bernoulli.theory(Q)
    assert [(r.kind, r.number, r.equation) for r in theory.relations] == expected
