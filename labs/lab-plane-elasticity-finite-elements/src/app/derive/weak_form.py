"""Lecture: the weak form: from equilibrium to a(u, v) = F(v) on a rectangle.

Multiply (35) by a test field v_i, integrate over the rectangle
[0, L] x [-h/2, h/2] of width b, and move one derivative onto v_i. The
divergence theorem is shown by integrating each d/dx and d/dz term by
SymPy: what is left is the boundary term v_i sigma_ij m_j on the four
edges. Symmetry of the stress turns v_i,j into eps_ij(v).
"""

from __future__ import annotations

import sympy as sp

from app.derive.display import plain
from app.derive.equilibrium import BETA
from app.derive.kinematics import strain_tensor
from app.derive.model import Derivation, Step
from app.derive.rectangle import AREA, EDGES, PAIRS, SIGMA, edge_integrals
from app.derive.symbols import (
    COORDS,
    D_IJKL,
    DISPLACEMENT,
    EDGE_WORK,
    EPS_IJ_V,
    EPS_KL_U,
    SIGMA_EPS_V,
    TEST,
    B,
)
from app.derive.tensors import Tensor4, general_tensor
from app.derive.weak_form_steps import (
    divergence_line,
    f_terms,
    product_rule_line,
    shear_terms,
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
    body = sp.Integral(sum(v[i] * BETA[i] for i in range(2)) * B, *AREA)
    a = sp.Integral(bilinear_integrand(DISPLACEMENT, v) * B, *AREA)
    summed = sp.Integral(EPS_IJ_V * D_IJKL * EPS_KL_U * B, *AREA)
    f = body + edge_integrals()
    steps = (
        Step(
            "The strong form",
            tuple(sp.Eq(divergence[i] + BETA[i], 0) for i in range(2)),
            "Equilibrium (35) with the symmetric stress; t_i = tbar_i on the loaded "
            "edges, u_i prescribed on the others. A field written without (x, z) "
            "is that field at the point (x, z).",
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
            tuple(product_rule_line(i, j) for i, j in PAIRS),
            "v_i sigma_ij,j = (v_i sigma_ij),j - v_i,j sigma_ij, one line per "
            "pair (i, j); summed, the four lines give the whole integrand.",
        ),
        Step(
            "Divergence theorem on the rectangle",
            tuple(divergence_line(i, j) for i, j in PAIRS),
            "SymPy integrates each d/dx and d/dz term to its two edges; with the "
            "outward normal m this is the edge integral of v_i sigma_ij m_j = v_i t_i.",
        ),
        Step(
            "Symmetry of the stress",
            (shear_terms(),),
            "sigma_ij = sigma_ji: the two shear terms of v_i,j sigma_ij share "
            "sigma_xz and add to 2 sigma_xz eps_xz(v); the normal terms are already "
            "sigma_xx eps_xx(v) and sigma_zz eps_zz(v). So v_i,j sigma_ij = "
            "sigma_ij eps_ij(v).",
        ),
        Step(
            "Collect",
            (sp.Eq(sp.Integral(SIGMA_EPS_V * B, *AREA), plain(body) + EDGE_WORK),),
            "Summed over i and j. The interior term on the left; on the right the "
            "body force and the four edge integrals of step 4, where "
            "v_i sigma_ij m_j = v_i t_i (36).",
        ),
        Step(
            "The weak form (42)",
            (
                sp.Eq(sp.Symbol("a(u, v)"), summed),
                *f_terms(),
                sp.Eq(sp.Symbol("a(u, v)"), sp.Symbol("F(v)")),
            ),
            "With sigma_ij = D_ijkl eps_kl(u), summed over i, j, k, l, and "
            "t_i = tbar_i (v_i = 0 where u_i is prescribed): a(u, v) = F(v) for "
            "every admissible v. F(v) is the body force plus the four edges: the "
            "root x = 0, the tip x = L, the top z = -h/2 and the bottom z = h/2 "
            "(z points down). D_ijkl is (37); for plane strain it keeps lambda, "
            "for plane stress lambda becomes lambda-bar (39).",
        ),
    )
    return Derivation(
        topic="weak-form",
        title="From equilibrium to the weak form",
        steps=tuple(
            Step(st.title, tuple(plain(e) for e in st.equations), st.note)
            for st in steps
        ),
        result={
            "a": a,
            "F": f,
            "weak_form": sp.Eq(a, f),
            "boundary_residual": _boundary_residual(flux),
            "product_rule_residual": sp.expand(
                sum(sp.diff(flux[j], COORDS[j]) for j in range(2))
                - gradient_term
                - product_rule
            ),
            "symmetry_residual": sp.expand(gradient_term - strain_term),
        },
    )
