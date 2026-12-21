"""Lecture: plane stress and plane strain: the 3 x 3 matrix D from the 3D law.

y is out of the plane. Plane stress (a thin plate, part 1's beam of
width b) has sigma_yy = 0, which eliminates eps_yy and turns lambda
into lambda-bar; plane strain (a long body) has eps_yy = 0 and keeps
lambda, at the price of a sigma_yy. Either way D is read off as the
coefficients of sigma_V in eps_V.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import (
    EPS_XX,
    EPS_XZ,
    EPS_YY,
    EPS_ZZ,
    GAMMA_XZ,
    LAM,
    LAM_BAR,
    MU,
    SIG_XX,
    SIG_XZ,
    SIG_ZZ,
    STRESS,
)
from app.derive.tensors import contract, isotropic, lame_constants

SIGMA_YY = sp.Symbol("σ_yy", real=True)
SIGMA_V = sp.Matrix([SIG_XX, SIG_ZZ, SIG_XZ])
EPS_V = sp.Matrix([EPS_XX, EPS_ZZ, GAMMA_XZ])


def _three_d_stress(eps_yy: sp.Expr) -> sp.Matrix:
    """sigma of the 3D law for in-plane strain plus eps_yy, axes x, z, y."""
    eps = sp.Matrix([[EPS_XX, EPS_XZ, 0], [EPS_XZ, EPS_ZZ, 0], [0, 0, eps_yy]])
    return contract(isotropic(LAM, MU), eps)


def _voigt_matrix(sigma: sp.Matrix) -> sp.Matrix:
    """D as the coefficients of [s_xx, s_zz, s_xz] in [e_xx, e_zz, gamma_xz]."""
    sigma_v = sp.Matrix([sigma[0, 0], sigma[1, 1], sigma[0, 1]])
    return sigma_v.subs(EPS_XZ, GAMMA_XZ / 2).jacobian(EPS_V)


def derive_plane_stress() -> Derivation:
    """sigma_yy = 0 eliminates eps_yy; D with lambda-bar, (39)."""
    sigma = _three_d_stress(EPS_YY)
    eps_yy = sp.solve(sp.Eq(sigma[2, 2], 0), EPS_YY)[0]
    in_plane = sp.simplify(sigma.subs(EPS_YY, eps_yy)[:2, :2])
    # (39) lambda-bar: read off sigma_xx as the coefficient of eps_zz
    lam_bar = sp.factor(sp.diff(in_plane[0, 0], EPS_ZZ))
    eps = sp.Matrix([[EPS_XX, EPS_XZ], [EPS_XZ, EPS_ZZ]])
    with_bar = LAM_BAR * eps.trace() * sp.eye(2) + 2 * MU * eps
    residual = sp.simplify(in_plane - with_bar.subs(LAM_BAR, lam_bar))
    d = _voigt_matrix(with_bar)
    lame, _ = lame_constants()
    d_e_nu = sp.simplify(d.subs(LAM_BAR, lam_bar).subs(lame))
    steps = (
        Step(
            "The out-of-plane stress of the 3D law",
            (sp.Eq(SIGMA_YY, sigma[2, 2]),),
            "With eps_xy = eps_zy = 0, sigma_yy is the only new stress.",
        ),
        Step(
            "Plane stress: sigma_yy = 0",
            (sp.Eq(EPS_YY, eps_yy),),
            "The thickness contracts freely; eps_yy follows from the in-plane strain.",
        ),
        Step(
            "The in-plane stress",
            (sp.Eq(STRESS, in_plane, evaluate=False),),
            "The 3D law with eps_yy eliminated.",
        ),
        Step(
            "lambda becomes lambda-bar",
            (
                sp.Eq(
                    LAM_BAR,
                    # sigma_xx as a function of the in-plane strains, so the
                    # derivative prints as the partial it is
                    sp.Derivative(
                        sp.Function("σ_xx")(EPS_XX, EPS_ZZ), EPS_ZZ, evaluate=False
                    ),
                    evaluate=False,
                ),
                sp.Eq(LAM_BAR, lam_bar),
            ),
            "The coefficient of eps_zz in sigma_xx plays the part of lambda.",
        ),
        Step(
            "The 2D law with lambda-bar",
            (
                sp.Eq(STRESS, with_bar, evaluate=False),
                sp.Eq(sp.Symbol("difference"), residual, evaluate=False),
            ),
            "Step 3 minus lambda-bar tr(eps) 1 + 2 mu eps, with this lambda-bar: "
            "every entry is zero.",
        ),
        Step(
            "The plane-stress matrix (39)",
            (sp.Eq(SIGMA_V, sp.MatMul(d, EPS_V, evaluate=False), evaluate=False),),
            "The 2D isotropic matrix, lambda-bar in place of lambda.",
        ),
        Step(
            "In E and nu",
            (sp.Eq(sp.Symbol("D"), d_e_nu, evaluate=False),),
            "With (38): E / (1 - nu^2) times the familiar pattern.",
        ),
    )
    return Derivation(
        topic="plane-stress",
        title="Plane stress",
        steps=steps,
        result={
            "D": d,
            "lambda_bar": lam_bar,
            "sigma_xx_in_plane": in_plane[0, 0],
            "D_in_E_nu": d_e_nu,
            "eps_out_of_plane": eps_yy,
            "residual": residual,
        },
    )


def derive_plane_strain() -> Derivation:
    """eps_yy = 0 keeps lambda; D of (40), and the sigma_yy it costs."""
    sigma = _three_d_stress(sp.S.Zero)
    d = _voigt_matrix(sigma)
    steps = (
        Step(
            "Plane strain: eps_yy = 0",
            (sp.Eq(STRESS, sigma[:2, :2], evaluate=False),),
            "The in-plane stress of the 3D law, with lambda unchanged.",
        ),
        Step(
            "The plane-strain matrix (40)",
            (sp.Eq(SIGMA_V, sp.MatMul(d, EPS_V, evaluate=False), evaluate=False),),
            "The same pattern as plane stress, with lambda.",
        ),
        Step(
            "The stress that holds the thickness",
            (sp.Eq(SIGMA_YY, sigma[2, 2]),),
            "Not zero: the body must be held at both faces to keep eps_yy = 0.",
        ),
    )
    return Derivation(
        topic="plane-strain",
        title="Plane strain",
        steps=steps,
        result={"D": d, "sigma_out_of_plane": sigma[2, 2]},
    )
