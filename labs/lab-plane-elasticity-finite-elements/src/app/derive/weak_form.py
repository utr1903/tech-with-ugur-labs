"""Lecture: the weak form: from equilibrium to a(u, v) = F(v) on a rectangle.

Multiply (35) by a test field v_i, integrate over the rectangle
[0, L] x [-h/2, h/2] of width b, and move one derivative onto v_i. The
divergence theorem is shown by integrating each d/dx and d/dz term by
SymPy: what is left is the boundary term v_i sigma_ij m_j on the four
edges. Symmetry of the stress turns v_i,j into eps_ij(v).
"""

from __future__ import annotations

from itertools import product

import sympy as sp

from app.derive.equilibrium import BETA, STRESS_FIELD
from app.derive.kinematics import strain_tensor
from app.derive.model import Derivation, Step
from app.derive.symbols import (
    COORDS,
    DISPLACEMENT,
    EPS_IJ_V,
    EPS_KL_U,
    TEST,
    B,
    H,
    L,
    X,
    Z,
)
from app.derive.tensors import Tensor4, general_tensor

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


def bilinear_integrand(
    u: tuple[sp.Expr, sp.Expr],
    v: tuple[sp.Expr, sp.Expr],
    d: Tensor4 = general_tensor,
) -> sp.Expr:
    """eps_ij(v) D_ijkl eps_kl(u), the integrand of a(u, v) in (42)."""
    eps_u, eps_v = strain_tensor(u), strain_tensor(v)
    # (42) a(u, v) = integral of eps_ij(v) D_ijkl eps_kl(u) b dA
    return sp.expand(
        sum(
            eps_v[i, j] * d(i, j, k, el) * eps_u[k, el]
            for i, j in PAIRS
            for k, el in PAIRS
        )
    )


def _edge_integrals(*, prescribed: bool) -> sp.Expr:
    """Sum over the edges of v_i t_i b ds: t_i = tbar_i, or sigma_ij m_j (36)."""
    total = sp.S.Zero
    for where, normal, along in EDGES:
        traction = (
            T_BAR
            if prescribed
            else tuple(sum(SIGMA[i, j] * normal[j] for j in range(2)) for i in range(2))
        )
        integrand = sum(TEST[i] * traction[i] for i in range(2)).subs(where)
        total += sp.Integral(integrand * B, along)
    return total


def _boundary_residual(flux: tuple[sp.Expr, sp.Expr]) -> sp.Expr:
    """Integrated d/dx and d/dz terms minus the edge integrands: zero."""
    residual = sp.S.Zero
    for axis_index, coordinate in enumerate(COORDS):
        bounds = AREA[axis_index][1:]
        across = sp.integrate(
            sp.Derivative(flux[axis_index], coordinate), (coordinate, *bounds)
        )
        edges = [e for e in EDGES if coordinate in e[0]]
        on_edges = sum(
            sum(TEST[i] * SIGMA[i, j] * normal[j] for i, j in PAIRS).subs(where)
            for where, normal, _ in edges
        )
        residual += sp.expand(across - on_edges)
    return residual


def derive_weak_form() -> Derivation:
    """Test field, product rule, divergence theorem, symmetry, then (42)."""
    v = TEST
    flux = tuple(sum(v[i] * SIGMA[i, j] for i in range(2)) for j in range(2))
    divergence = tuple(
        sum(sp.diff(SIGMA[i, j], COORDS[j]) for j in range(2)) for i in range(2)
    )
    gradient_term = sum(sp.diff(v[i], COORDS[j]) * SIGMA[i, j] for i, j in PAIRS)
    eps_v = strain_tensor(v)
    strain_term = sum(eps_v[i, j] * SIGMA[i, j] for i, j in PAIRS)
    product_rule = sum(v[i] * divergence[i] for i in range(2))
    flux_divergence = sum(sp.Derivative(flux[j], COORDS[j]) for j in range(2))
    body = sp.Integral(sum(v[i] * BETA[i] for i in range(2)) * B, *AREA)
    a = sp.Integral(bilinear_integrand(DISPLACEMENT, v) * B, *AREA)
    summed = sp.Integral(EPS_IJ_V * sp.Symbol("D_ijkl") * EPS_KL_U * B, *AREA)
    f = body + _edge_integrals(prescribed=True)
    weak = sp.Eq(a, f)
    steps = (
        Step(
            "The strong form",
            tuple(sp.Eq(divergence[i] + BETA[i], 0) for i in range(2)),
            "Equilibrium (35) with the symmetric stress; t_i = tbar_i on the loaded "
            "edges, u_i prescribed on the others.",
        ),
        Step(
            "Multiply by a test field v_i and integrate",
            (
                sp.Eq(
                    sp.Integral(
                        sum(v[i] * (divergence[i] + BETA[i]) for i in range(2)) * B,
                        *AREA,
                    ),
                    0,
                ),
            ),
            "The equations hold on average against every v_i.",
        ),
        Step(
            "Product rule",
            (sp.Eq(product_rule, flux_divergence - gradient_term),),
            "v_i sigma_ij,j = (v_i sigma_ij),j - v_i,j sigma_ij; "
            "the difference is zero.",
        ),
        Step(
            "Divergence theorem on the rectangle",
            tuple(
                sp.Eq(
                    B * sp.Integral(sp.Derivative(flux[j], COORDS[j]), *order),
                    B
                    * sp.Integral(
                        sp.integrate(sp.Derivative(flux[j], COORDS[j]), order[0]),
                        order[1],
                    ),
                )
                for j, order in enumerate((AREA, AREA[::-1]))
            ),
            "SymPy integrates each d/dx and d/dz term to its two edges; with the "
            "outward normal m this is the edge integral of v_i sigma_ij m_j = v_i t_i.",
        ),
        Step(
            "Symmetry of the stress",
            (sp.Eq(gradient_term, strain_term),),
            "sigma_ij = sigma_ji keeps only the symmetric part of v_i,j, "
            "which is eps_ij(v).",
        ),
        Step(
            "Collect",
            (
                sp.Eq(
                    sp.Integral(strain_term * B, *AREA),
                    body + _edge_integrals(prescribed=False),
                ),
            ),
            "The interior term on the left; the body force and the edge "
            "tractions on the right.",
        ),
        Step(
            "The weak form (42)",
            (
                sp.Eq(sp.Symbol("a(u, v)"), summed),
                sp.Eq(sp.Symbol("F(v)"), f),
                sp.Eq(sp.Symbol("a(u, v)"), sp.Symbol("F(v)")),
            ),
            "With sigma_ij = D_ijkl eps_kl(u), summed over i, j, k, l, and "
            "t_i = tbar_i (v_i = 0 where u_i is prescribed): a(u, v) = F(v) for "
            "every admissible v. D_ijkl is (37); for plane strain it keeps "
            "lambda, for plane stress lambda becomes lambda-bar (39).",
        ),
    )
    return Derivation(
        topic="weak-form",
        title="From equilibrium to the weak form",
        steps=steps,
        result={
            "a": a,
            "F": f,
            "weak_form": weak,
            "boundary_residual": _boundary_residual(flux),
            "product_rule_residual": sp.expand(
                sum(sp.diff(flux[j], COORDS[j]) for j in range(2))
                - gradient_term
                - product_rule
            ),
            "symmetry_residual": sp.expand(gradient_term - strain_term),
        },
    )
