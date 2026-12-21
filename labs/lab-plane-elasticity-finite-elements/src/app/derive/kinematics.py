"""Lecture: kinematics: strain from displacement, and the rigid-body motions.

u(x, z) and w(x, z) are left as undefined functions, so every step
holds for any displacement field. The rigid-body motions are found as
the general solution of zero strain, through the identity that writes
every second derivative of u_i as derivatives of the strain.
"""

from __future__ import annotations

from itertools import product

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import (
    COORDS,
    DISPLACEMENT,
    EPS_XX,
    EPS_ZZ,
    GAMMA_XZ,
    GRAD_U,
    STRAIN,
    TAU1,
    TAU2,
    THETA,
    X,
    Z,
)

# The operator entries of S: d/dx and d/dz, printed as fractions in LaTeX
DX = sp.Symbol("∂/∂x")
DZ = sp.Symbol("∂/∂z")


def strain_tensor(fields: tuple[sp.Expr, sp.Expr]) -> sp.Matrix:
    """eps_ij = (u_i,j + u_j,i) / 2 of a displacement field, as in (33)."""
    # (33) eps_ij = (u_i,j + u_j,i) / 2
    return sp.Matrix(
        2,
        2,
        lambda i, j: (
            (sp.diff(fields[i], COORDS[j]) + sp.diff(fields[j], COORDS[i])) / 2
        ),
    )


def apply_operator(op: sp.Matrix, fields: tuple[sp.Expr, sp.Expr]) -> sp.Matrix:
    """S u: each d/dx or d/dz entry differentiates the field in its column."""
    by_symbol = {DX: X, DZ: Z}

    def entry(r: int, c: int) -> sp.Expr:
        """One operator entry applied to field c; zero entries give zero."""
        symbol = op[r, c]
        return sp.diff(fields[c], by_symbol[symbol]) if symbol != 0 else sp.S.Zero

    return sp.Matrix(op.rows, 1, lambda r, _c: sum(entry(r, c) for c in range(2)))


def derive_strain() -> Derivation:
    """Displacement gradient, strain tensor, Voigt column and the operator S."""
    u = sp.Matrix(DISPLACEMENT)
    gradient = u.jacobian(COORDS)
    eps = strain_tensor(DISPLACEMENT)
    voigt = sp.Matrix([eps[0, 0], eps[1, 1], 2 * eps[0, 1]])
    op = sp.ImmutableMatrix([[DX, 0], [0, DZ], [DZ, DX]])
    eps_v = sp.Matrix([EPS_XX, EPS_ZZ, GAMMA_XZ])
    steps = (
        Step(
            "The displacement gradient",
            (sp.Eq(GRAD_U, gradient, evaluate=False),),
            "Row i, column j holds u_i,j, the change of u_i along x_j.",
        ),
        Step(
            "Its symmetric part is the strain (33)",
            (sp.Eq(STRAIN, eps, evaluate=False),),
            "The skew part is a small rotation and stretches nothing.",
        ),
        Step(
            "The Voigt column",
            (sp.Eq(eps_v, voigt, evaluate=False),),
            "The third entry is the engineering shear strain, twice eps_xz.",
        ),
        Step(
            "The operator S",
            (
                sp.Eq(
                    sp.MatMul(op, sp.ImmutableMatrix(u), evaluate=False),
                    sp.ImmutableMatrix(voigt),
                    evaluate=False,
                ),
            ),
            "Each entry of S differentiates the displacement in its column.",
        ),
    )
    return Derivation(
        topic="strain",
        title="Strain from displacement",
        steps=steps,
        result={"voigt_operator": op, "strain": eps, "voigt": voigt},
    )


def _identity_residuals() -> tuple[sp.Expr, ...]:
    """u_i,jk - (eps_ij,k + eps_ik,j - eps_jk,i) for all eight (i, j, k)."""
    eps = strain_tensor(DISPLACEMENT)
    return tuple(
        sp.expand(
            sp.diff(DISPLACEMENT[i], COORDS[j], COORDS[k])
            - (
                sp.diff(eps[i, j], COORDS[k])
                + sp.diff(eps[i, k], COORDS[j])
                - sp.diff(eps[j, k], COORDS[i])
            )
        )
        for i, j, k in product(range(2), repeat=3)
    )


def derive_rigid_body() -> Derivation:
    """Zero strain forces linear fields, and linear fields with zero strain are (34)."""
    # one instance written out: u_,zz = 2 eps_xz,z - eps_zz,x
    eps_xz, eps_zz = (sp.Function(f"ε_{n}")(X, Z) for n in ("xz", "zz"))
    eps = strain_tensor(DISPLACEMENT)
    instance = sp.Eq(
        sp.Derivative(DISPLACEMENT[0], Z, Z),
        2 * sp.Derivative(eps_xz, Z) - sp.Derivative(eps_zz, X),
    )
    in_fields = sp.Eq(
        sp.Derivative(DISPLACEMENT[0], Z, Z),
        2 * sp.Derivative(eps[0, 1], Z, evaluate=False)
        - sp.Derivative(eps[1, 1], X, evaluate=False),
        evaluate=False,
    )
    a0, a1, a2, b0, b1, b2 = sp.symbols("a_0 a_1 a_2 b_0 b_1 b_2", real=True)
    linear = (a0 + a1 * X + a2 * Z, b0 + b1 * X + b2 * Z)
    zero = strain_tensor(linear)
    conditions = tuple(sp.Eq(e, 0) for e in (zero[0, 0], zero[1, 1], 2 * zero[0, 1]))
    solved = sp.solve(conditions, (a1, b2, a2), dict=True)[0]
    rename = {a0: TAU1, b0: TAU2, b1: THETA}
    general = tuple(f.subs(solved).subs(rename) for f in linear)
    residuals = _identity_residuals()
    steps = (
        Step(
            "Second derivatives are strain derivatives",
            (
                instance,
                in_fields,
                sp.Eq(sp.Symbol("differences"), sp.Tuple(*residuals)),
            ),
            "u_i,jk = eps_ij,k + eps_ik,j - eps_jk,i; one instance written out, "
            "then the differences for all eight (i, j, k), all zero.",
        ),
        Step(
            "Zero strain leaves a linear field",
            (sp.Eq(sp.Tuple(*DISPLACEMENT), sp.Tuple(*linear)),),
            "With every eps_ij = 0 every second derivative vanishes.",
        ),
        Step(
            "Zero strain of the linear field",
            (*conditions, sp.Eq(a2, solved[a2])),
            "eps_xx, eps_zz and 2 eps_xz vanish: three conditions on six "
            "constants leave three free ones, a_0, b_0 and b_1.",
        ),
        Step(
            "The rigid-body motions (34)",
            (sp.Eq(sp.Tuple(*DISPLACEMENT), sp.Tuple(*general)),),
            "Two translations tau_1, tau_2 and a small rotation theta: "
            "nothing else moves the body without straining it.",
        ),
    )
    return Derivation(
        topic="rigid-body",
        title="The rigid-body motions are the fields of zero strain",
        steps=steps,
        result={
            "general": general,
            "identity_residuals": residuals,
            "strain_of_general": strain_tensor(general),
        },
    )
