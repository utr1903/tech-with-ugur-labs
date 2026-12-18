"""Checks for the bar theory: equations (1) to (4)."""

from __future__ import annotations

import sympy as sp

from app.symbols import EA, NF, Q, U, X
from app.theory import bar


def test_bar_governing_equation() -> None:
    # Property: (EA u')' + q = 0 follows from the three relations.
    t = bar.theory(EA, Q)
    assert sp.simplify(t.governing[0].lhs - (sp.diff(EA * sp.diff(U, X), X) + Q)) == 0
    assert t.governing[0].rhs == 0


def test_bar_governing_equation_holds_for_a_varying_stiffness() -> None:
    # Property: a stiffness that varies with x stays inside the derivative.
    t = bar.theory(EA * (1 - X), Q)
    expected = sp.diff(EA * (1 - X) * sp.diff(U, X), X) + Q
    assert sp.simplify(t.governing[0].lhs - expected) == 0


def test_bar_governing_has_only_the_unknown() -> None:
    # Property: the force N is eliminated; only u remains as a function.
    g = bar.theory(EA, Q).governing[0]
    assert g.atoms(sp.Function) == {U}
    assert not g.has(NF)


def test_bar_relations_are_numbered_one_to_four() -> None:
    # Property: the relations carry the README equation numbers.
    t = bar.theory(EA, Q)
    assert t.name == "bar"
    assert t.unknowns == (U,)
    assert [r.number for r in t.relations] == ["(1)", "(2)", "(3)", "(4)"]
    assert [r.kind for r in t.relations] == [
        "equilibrium",
        "kinematics",
        "material law",
        "section force",
    ]
