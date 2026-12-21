"""Lecture: the exact solutions: each field satisfies every equation it must.

From the closed-form displacements: the strain (33), the stress of the
plane-stress law (39) against the closed-form stress, equilibrium (35)
with no body force, and the traction conditions (36) on the edges:
traction-free top and bottom, and the resultant the end carries.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import G
from app.derive.exact_fields import CASES, closed_form, exact_field
from app.derive.kinematics import strain_tensor
from app.derive.model import Derivation, Step
from app.derive.strain_matrix import plane_stress_d
from app.derive.symbols import SECOND_MOMENT, B, H, L, M, P, X, Z
from app.errors import CaseError

__all__ = ["CASES", "derive_exact", "exact_field"]

CASE_TOPICS = {
    "patch": ("exact-patch", "The patch field"),
    "cantilever-end-moment": ("exact-end-moment", "Pure bending of the cantilever"),
    "cantilever-end-shear": ("exact-end-shear", "The cantilever with an end shear"),
}
SECTION = {SECOND_MOMENT: B * H**3 / 12}
NAMES = {
    key: sp.Symbol(key.replace("sigma", "σ"))
    for key in ("sigma_xx", "sigma_zz", "sigma_xz")
}


def _tractions(case: str, sigma: sp.Matrix) -> tuple[sp.Eq, ...]:
    """Each traction condition as `condition = residual`; residuals are 0."""
    if case == "patch":
        return ()
    found: list[sp.Eq] = []
    for side in (-1, 1):
        # (36) t_i = sigma_ij m_j with m = (0, side) on z = side h/2
        t = sigma[:, 1].subs(Z, side * H / 2) * side
        found.extend(
            sp.Eq(sp.Function(f"t_{a}")(side * H / 2), sp.simplify(v))
            for a, v in zip("xz", t, strict=True)
        )
    # The end's axial force N, shear V and moment M against the load there
    target = (0, P, 0) if case == "cantilever-end-shear" else (0, 0, M)
    density = (sigma[0, 0], sigma[0, 1], sigma[0, 0] * Z)
    for name, f, load in zip("NVM", density, target, strict=True):
        value = sp.integrate(f.subs(X, L) * B, (Z, -H / 2, H / 2)) - load
        found.append(
            sp.Eq(sp.Function(name)(L) - load, sp.simplify(value.subs(SECTION)))
        )
    return tuple(found)


def derive_exact(case: str) -> Derivation:
    """Strain, law, equilibrium and tractions of one exact field."""
    if case not in CASES:
        raise CaseError(f"unknown case {case!r}; valid cases: {', '.join(CASES)}")
    field = exact_field(case)
    eps = strain_tensor((field["u"], field["w"]))
    eps_v = sp.Matrix([eps[0, 0], eps[1, 1], 2 * eps[0, 1]]).applyfunc(sp.simplify)
    law = (plane_stress_d() * eps_v).applyfunc(sp.simplify)
    stated = sp.Matrix([field["sigma_xx"], field["sigma_zz"], field["sigma_xz"]])
    residual_law = tuple(sp.simplify(v) for v in law - stated)
    sigma = sp.Matrix([[stated[0], stated[2]], [stated[2], stated[1]]])
    # (35) sigma_ij,j + beta_i = 0 with beta = 0
    equilibrium = tuple(
        sp.simplify(sp.diff(sigma[i, 0], X) + sp.diff(sigma[i, 1], Z)) for i in range(2)
    )
    tractions = _tractions(case, sigma)
    typed_with_g = any(closed_form(case)[k].has(G) for k in ("u", "w"))
    topic, title = CASE_TOPICS[case]
    steps: tuple[Step, ...] = (
        Step(
            "The displacement field",
            (
                sp.Eq(sp.Symbol("u"), closed_form(case)["u"]),
                sp.Eq(sp.Symbol("w"), closed_form(case)["w"]),
            ),
            "Typed from the closed form"
            + ("; below G = E / (2 (1 + nu))." if typed_with_g else "."),
        ),
        Step(
            "Its strain (33)",
            (sp.Eq(sp.Symbol("ε_V"), eps_v, evaluate=False),),
            "eps_xx = u_,x, eps_zz = w_,z, gamma_xz = u_,z + w_,x.",
        ),
        Step(
            "The plane-stress law (39) gives the stated stress",
            tuple(sp.Eq(NAMES[k], v) for k, v in zip(NAMES, law, strict=True))
            + (
                sp.Eq(
                    sp.Symbol("law - stated"), sp.Matrix(residual_law), evaluate=False
                ),
            ),
            "D eps_V minus the closed-form stress simplifies to zero.",
        ),
        Step(
            "Equilibrium (35), no body force",
            tuple(
                sp.Eq(sp.Symbol(f"σ_{a}j,j"), r)
                for a, r in zip("xz", equilibrium, strict=True)
            ),
            "Both components vanish everywhere in the body.",
        ),
    )
    if tractions:
        steps += (
            Step(
                "Traction conditions (36)",
                tractions,
                "Top and bottom are traction-free; at x = L the resultants with "
                "I = b h^3 / 12 are the end load, so each line is zero.",
            ),
        )
    return Derivation(
        topic=topic,
        title=title,
        steps=steps,
        result={
            "field": field,
            "strain": eps_v,
            "residual_law": residual_law,
            "residual_equilibrium": equilibrium,
            "residual_traction": tuple(t.rhs for t in tractions),
        },
    )
