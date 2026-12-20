"""Lecture: the weak form: the rectangle it is derived on, its stress and edges.

The rectangle [0, L] x [-h/2, h/2] of width b, the symmetric stress
field on it and, per edge, the edge integral of v_i tbar_i b ds. Shared by
the algebra of `weak_form.py` and the recorded steps of
`weak_form_steps.py`.
"""

from __future__ import annotations

from itertools import product

import sympy as sp

from app.derive.equilibrium import STRESS_FIELD
from app.derive.symbols import TEST, B, H, L, X, Z

PAIRS = tuple(product(range(2), repeat=2))
# The stress, symmetric by the moment balance: sigma_zx is sigma_xz
SIGMA = sp.Matrix(
    [[STRESS_FIELD[0][0], STRESS_FIELD[0][1]], [STRESS_FIELD[0][1], STRESS_FIELD[1][1]]]
)
T_BAR = (sp.Function("tbar_x")(X, Z), sp.Function("tbar_z")(X, Z))
AREA = ((X, 0, L), (Z, -H / 2, H / 2))
# The four edges: where, the outward normal m, and the variable along it
EDGES = (
    ({X: L}, (1, 0), (Z, -H / 2, H / 2)),
    ({X: 0}, (-1, 0), (Z, -H / 2, H / 2)),
    ({Z: H / 2}, (0, 1), (X, 0, L)),
    ({Z: -H / 2}, (0, -1), (X, 0, L)),
)


def edge_terms() -> tuple[sp.Integral, ...]:
    """Per edge, in the order of EDGES, v_i tbar_i b ds."""
    terms = []
    for where, _normal, along in EDGES:
        integrand = sum(TEST[i] * T_BAR[i] for i in range(2)).subs(where)
        terms.append(sp.Integral(integrand * B, along))
    return tuple(terms)


def edge_integrals() -> sp.Expr:
    """Sum over the four edges of v_i tbar_i b ds."""
    return sum(edge_terms(), sp.S.Zero)
