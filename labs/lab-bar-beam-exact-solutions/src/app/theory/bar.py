"""Lecture step 1: the bar, equations (1) to (4).

Builds the bar theory for a given axial stiffness and load. The
governing equation is derived by substituting (4) into (1).
"""

from __future__ import annotations

import sympy as sp

from app.symbols import EPS, NF, SIG, E, U, X
from app.theory.model import Relation, Theory, eliminate


def theory(stiffness: sp.Expr, load: sp.Expr) -> Theory:
    """The bar theory for axial stiffness EA (a constant or a function of x)."""
    n_prime = sp.Eq(sp.diff(NF, X) + load, 0)  # (1) N' + q = 0
    strain = sp.Eq(EPS, sp.diff(U, X))  # (2) epsilon = u'
    hooke = sp.Eq(SIG, E * EPS)  # (3) sigma = E epsilon
    # (4) is (2) and (3) integrated over the cross-section: N = integral of sigma dA
    # = EA u', which is why (2) and (3) do not enter the substitution below
    force = sp.Eq(NF, stiffness * sp.diff(U, X))  # (4) N = EA u'

    # (EA u')' + q = 0
    governing = eliminate(n_prime, force.lhs, force.rhs)
    return Theory(
        name="bar",
        unknowns=(U,),
        relations=(
            Relation("equilibrium", "(1)", n_prime),
            Relation("kinematics", "(2)", strain),
            Relation("material law", "(3)", hooke),
            Relation("section force", "(4)", force),
        ),
        governing=(governing,),
    )
