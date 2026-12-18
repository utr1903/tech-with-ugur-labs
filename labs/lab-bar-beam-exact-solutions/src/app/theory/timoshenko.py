"""Lecture step 3: the Timoshenko beam, equations (10) to (13).

Builds the theory for a given distributed load. Both governing
equations come from substituting (10) and (11) into the equilibrium
relations (5) and (6).
"""

from __future__ import annotations

import sympy as sp

from app.symbols import EI, KGA, MF, PHI, VF, W, X
from app.theory.model import Relation, Theory, as_zero, eliminate, scaled


def theory(load: sp.Expr) -> Theory:
    """The Timoshenko beam theory under the distributed load q."""
    shear = sp.Eq(sp.diff(VF, X), -load)  # (5) V' = -q
    moment_slope = sp.Eq(sp.diff(MF, X), VF)  # (6) M' = V
    # (10) and (11) are the kinematics and Hooke's law integrated over the
    # cross-section, so no strain or stress relation enters the substitution
    moment = sp.Eq(MF, -EI * sp.diff(PHI, X))  # (10) M = -EI phi'
    shear_force = sp.Eq(VF, KGA * (sp.diff(W, X) - PHI))  # (11) V = kGA (w' - phi)

    # (12) (kGA (w' - phi))' + q = 0
    force = eliminate(as_zero(shear), shear_force.lhs, shear_force.rhs)
    # (13) M' - V = 0 becomes -(EI phi')' - kGA (w' - phi) = 0; the factor
    # -1 reads (EI phi')' + kGA (w' - phi) = 0
    in_fields = eliminate(as_zero(moment_slope), moment.lhs, moment.rhs)
    balance = scaled(eliminate(in_fields, shear_force.lhs, shear_force.rhs), -1)
    return Theory(
        name="timoshenko",
        unknowns=(W, PHI),
        relations=(
            Relation("equilibrium", "(5)", shear),
            Relation("equilibrium", "(6)", moment_slope),
            Relation("section force", "(10)", moment),
            Relation("section force", "(11)", shear_force),
        ),
        governing=(force, balance),
    )
