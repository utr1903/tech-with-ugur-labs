"""Lecture step 2: the Euler-Bernoulli beam, equations (5) to (9).

Builds the theory for a given distributed load. The governing equation
is derived by eliminating V and then M from the equilibrium relations.
"""

from __future__ import annotations

import sympy as sp

from app.symbols import EI, EPS, MF, VF, W, X, Z
from app.theory.model import Relation, Theory, eliminate, scaled


def theory(load: sp.Expr) -> Theory:
    """The Euler-Bernoulli beam theory under the distributed load q."""
    shear = sp.Eq(sp.diff(VF, X), -load)  # (5) V' = -q
    moment_slope = sp.Eq(sp.diff(MF, X), VF)  # (6) M' = V
    strain = sp.Eq(EPS, -Z * sp.diff(W, X, 2))  # (7) epsilon = -z w''
    # (8) is (7) and Hooke's law integrated over the cross-section: M = integral
    # of z sigma dA = -EI w'', so (7) does not enter the substitution
    moment = sp.Eq(MF, -EI * sp.diff(W, X, 2))  # (8) M = -EI w''

    # V = M' turns V' = -q into M'' = -q; then M = -EI w'' gives
    # -(EI w'')'' = -q, and the factor -1 reads (EI w'')'' = q
    in_moment = eliminate(shear, moment_slope.rhs, moment_slope.lhs)
    governing = scaled(eliminate(in_moment, moment.lhs, moment.rhs), -1)
    return Theory(
        name="euler-bernoulli",
        unknowns=(W,),
        relations=(
            Relation("equilibrium", "(5)", shear),
            Relation("equilibrium", "(6)", moment_slope),
            Relation("kinematics", "(7)", strain),
            Relation("section force", "(8)", moment),
        ),
        governing=(governing,),
    )
