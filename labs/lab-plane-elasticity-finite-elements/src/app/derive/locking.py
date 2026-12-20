"""Lecture: shear locking: why a Q4 in bending is too stiff, and by how much.

Put the exact pure-bending nodal values on one ell_x by ell_z element.
Its bilinear field gets the bending strain right but adds a shear
strain the beam does not have (parasitic shear) and cannot contract
across its depth (the missing Poisson contraction). Under the same
moment the element bends less in the ratio of the two energies: zeta.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import ELL_X, ELL_Z, ZETA, dof_column
from app.derive.exact_fields import exact_field
from app.derive.model import Derivation, Step
from app.derive.q4 import derive_mapping_q4, rectangle_nodes
from app.derive.shape import shape_functions
from app.derive.strain_matrix import plane_stress_d
from app.derive.symbols import CHI, NU, SECOND_MOMENT, XI1, XI2, B, E, M, R, X, Z

ENERGY_H = sp.Symbol("U_h")
ENERGY = sp.Symbol("U")
AREA_LIMITS = ((X, -ELL_X / 2, ELL_X / 2), (Z, -ELL_Z / 2, ELL_Z / 2))


def _nodal_values() -> tuple[sp.Matrix, sp.Matrix]:
    """Exact pure-bending nodal values on the centred element, and with w = 0."""
    field = exact_field("cantilever-end-moment")
    chi_of_m = {M: CHI * E * SECOND_MOMENT}
    exact: list[sp.Expr] = []
    for x, z in rectangle_nodes():
        exact.extend(
            sp.simplify(field[k].subs(chi_of_m).subs({X: x, Z: z})) for k in ("u", "w")
        )
    bending = sp.Matrix([v if i % 2 == 0 else 0 for i, v in enumerate(exact)])
    return sp.Matrix(exact), bending


def _energy(density: sp.Expr) -> sp.Expr:
    """b times the integral of `density` over the element."""
    return sp.factor(B * sp.integrate(density, *AREA_LIMITS))


def derive_locking() -> Derivation:
    """Nodal pattern, the two stiffening parts, energies, then zeta = (55)."""
    exact_nodes, d = _nodal_values()
    to_x = {XI1: 2 * X / ELL_X, XI2: 2 * Z / ELL_Z}
    psi = [f.subs(to_x) for f in shape_functions("q4")]
    u_h = sp.factor(sum(f * d[2 * a] for a, f in enumerate(psi)))
    w_h = sp.factor(sum(f * d[2 * a + 1] for a, f in enumerate(psi)))
    eps_v = sp.Matrix(
        [sp.diff(u_h, X), sp.diff(w_h, Z), sp.diff(u_h, Z) + sp.diff(w_h, X)]
    )
    dd = plane_stress_d()
    normal = _energy((dd[0, 0] * eps_v[0] ** 2) / 2)
    shear = _energy((dd[2, 2] * eps_v[2] ** 2) / 2)
    k = derive_mapping_q4().result["stiffness_rectangle"]
    element = sp.factor((d.T * k * d)[0, 0] / 2)
    exact = sp.factor((E * SECOND_MOMENT * CHI) * CHI * ELL_X / 2).subs(
        SECOND_MOMENT, B * ELL_Z**3 / 12
    )
    zeta = sp.factor(sp.simplify((exact / element).subs(ELL_X, R * ELL_Z)))
    # (55) zeta = (1 - nu^2) / (1 + (1 - nu) r^2 / 2)
    formula = (1 - NU**2) / (1 + (1 - NU) * R**2 / 2)
    steps = (
        Step(
            "Exact nodal values on a centred element",
            (sp.Eq(dof_column(4), exact_nodes, evaluate=False),),
            "u = chi x z, w = -chi x^2/2 - nu chi z^2/2 at the corners "
            "(+-ell_x/2, +-ell_z/2). The four w are equal: a rigid translation, "
            "so the Poisson part of w never reaches a bilinear element's pattern.",
        ),
        Step(
            "The pattern without the translation",
            (sp.Eq(dof_column(4), d, evaluate=False),),
            "w = 0 at every node; the translation costs no energy.",
        ),
        Step(
            "The element's field",
            (sp.Eq(sp.Symbol("u_h"), u_h), sp.Eq(sp.Symbol("w_h"), w_h)),
            "x z is bilinear, so the element (subscript h) reproduces u exactly; "
            "its w is 0.",
        ),
        Step(
            "Its strain: parasitic shear",
            (sp.Eq(sp.Symbol("ε_h"), eps_v, evaluate=False),),
            "eps_xx = chi z is right; gamma_xz = chi x is not: the beam has "
            "no shear strain here.",
        ),
        Step(
            "Energy of the parasitic shear",
            (sp.Eq(sp.Symbol("U_shear"), shear),),
            "G gamma_xz^2 / 2 integrated: grows with ell_x^3, so long elements "
            "lock hardest.",
        ),
        Step(
            "Energy of the bending strain: no Poisson contraction",
            (sp.Eq(sp.Symbol("U_normal"), normal),),
            "eps_zz^h = 0 where the beam has -nu chi z: the depth cannot "
            "contract, and the modulus is E / (1 - nu^2) instead of E.",
        ),
        Step(
            "The element energy, from k_e",
            (
                sp.Eq(ENERGY_H, element),
                sp.Eq(
                    ENERGY_H - sp.Symbol("U_normal") - sp.Symbol("U_shear"),
                    sp.simplify(element - normal - shear),
                ),
            ),
            "1/2 d^T k_e d with the exact rectangle k_e: the two parts, nothing else.",
        ),
        Step(
            "The beam's energy",
            (sp.Eq(ENERGY, exact),),
            "M chi ell_x / 2 with M = E I chi and I = b ell_z^3 / 12.",
        ),
        Step(
            "The locking ratio (55)",
            (
                sp.Eq(ZETA, sp.Symbol("U") / ENERGY_H),
                sp.Eq(ZETA, zeta),
                sp.Eq(ZETA - formula, sp.simplify(zeta - formula)),
            ),
            "Under the same moment the curvature, and so the tip deflection, "
            "scales as 1 / stiffness, the inverse of the energy at the same chi; "
            "r = ell_x / ell_z.",
        ),
    )
    return Derivation(
        topic="locking",
        title="Shear locking of the four-node element",
        steps=steps,
        result={
            "zeta": zeta,
            "parasitic_shear": eps_v[2],
            "energy_normal": normal,
            "energy_shear": shear,
            "energy_element": element,
            "energy_exact": exact,
        },
    )
