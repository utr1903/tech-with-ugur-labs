"""Lecture: the weak form: the recorded steps that need more than one line.

The product rule and the divergence theorem one pair (i, j) at a time,
the two shear terms that symmetry joins, and F(v) as five named terms,
so that every printed line fits a terminal.
"""

from __future__ import annotations

import sympy as sp

from app.derive.equilibrium import BETA
from app.derive.kinematics import strain_tensor
from app.derive.rectangle import AREA, SIGMA, edge_terms
from app.derive.symbols import COORDS, F_BODY, F_EDGES, F_SUM, TEST, B, X, Z


def product_rule_line(i: int, j: int) -> sp.Eq:
    """v_i sigma_ij,j = (v_i sigma_ij),j - v_i,j sigma_ij for one pair (i, j)."""
    v, sigma, along = TEST[i], SIGMA[i, j], COORDS[j]
    return sp.Eq(
        v * sp.diff(sigma, along),
        sp.Derivative(v * sigma, along) - sigma * sp.diff(v, along),
        evaluate=False,
    )


def divergence_line(i: int, j: int) -> sp.Eq:
    """The (v_i sigma_ij),j term over the area, integrated to its two edges."""
    order = AREA if j == 0 else AREA[::-1]
    flux = TEST[i] * SIGMA[i, j]
    return sp.Eq(
        B * sp.Integral(sp.Derivative(flux, COORDS[j]), *order),
        B
        * sp.Integral(sp.integrate(sp.Derivative(flux, COORDS[j]), order[0]), order[1]),
    )


def shear_terms() -> sp.Eq:
    """The two shear terms of v_i,j sigma_ij: together 2 sigma_xz eps_xz(v)."""
    v, s_xz = TEST, SIGMA[0, 1]
    pair = sp.diff(v[0], Z) * s_xz + sp.diff(v[1], X) * s_xz
    return sp.Eq(pair, 2 * s_xz * strain_tensor(v)[0, 1], evaluate=False)


def f_terms() -> tuple[sp.Eq, ...]:
    """F(v) as its five named terms, then each term on its own line."""
    body = sp.Integral(sum(TEST[i] * BETA[i] for i in range(2)) * B, *AREA)
    edges = edge_terms()
    return (
        sp.Eq(sp.Symbol("F(v)"), F_SUM, evaluate=False),
        sp.Eq(F_BODY, body, evaluate=False),
        *(
            sp.Eq(name, e, evaluate=False)
            for name, e in zip(F_EDGES, edges, strict=True)
        ),
    )
