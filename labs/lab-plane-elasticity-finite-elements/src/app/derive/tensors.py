"""Lecture: the elasticity law: the isotropic tensor, Lame constants, the factor 2.

D_ijkl is built from Kronecker deltas, its symmetries are checked entry
by entry, and the Lame constants come from a tension test in three
dimensions. The Voigt column carries 2 eps_xz so that sigma_V^T eps_V
is the full double sum sigma_ij eps_ij.
"""

from __future__ import annotations

from collections.abc import Callable
from itertools import product

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import (
    DOUBLE_SUM,
    EPS_XX,
    EPS_XZ,
    EPS_ZZ,
    GAMMA_XZ,
    LAM,
    MU,
    NU,
    SIG_XX,
    SIG_XZ,
    SIG_ZZ,
    STRESS,
    VOIGT_NO_TWO,
    VOIGT_PRODUCT,
    E,
)

type Tensor4 = Callable[[int, int, int, int], sp.Expr]


def isotropic(lam: sp.Expr, mu: sp.Expr) -> Tensor4:
    """D_ijkl = lam d_ij d_kl + mu (d_ik d_jl + d_il d_jk), as in (37)."""

    def d(i: int, j: int, k: int, el: int) -> sp.Expr:
        """One entry of the isotropic tensor."""
        delta = sp.KroneckerDelta
        # (37) D_ijkl = lam d_ij d_kl + mu (d_ik d_jl + d_il d_jk)
        return lam * delta(i, j) * delta(k, el) + mu * (
            delta(i, k) * delta(j, el) + delta(i, el) * delta(j, k)
        )

    return d


def general_tensor(i: int, j: int, k: int, el: int) -> sp.Expr:
    """A general D_ijkl, one symbol per entry, D_1111 to D_2222: no law assumed."""
    return sp.Symbol(f"D_{i + 1}{j + 1}{k + 1}{el + 1}")


def contract(d: Tensor4, eps: sp.Matrix) -> sp.Matrix:
    """sigma_ij = D_ijkl eps_kl, summed over k and l, in any dimension."""
    n = eps.rows
    return sp.Matrix(
        n,
        n,
        lambda i, j: sp.expand(
            sum(d(i, j, k, el) * eps[k, el] for k, el in product(range(n), repeat=2))
        ),
    )


def symmetric(xx: sp.Expr, zz: sp.Expr, xz: sp.Expr) -> sp.Matrix:
    """The symmetric 2 x 2 tensor with these components."""
    return sp.Matrix([[xx, xz], [xz, zz]])


def _symmetry_residuals(d: Tensor4) -> tuple[sp.Expr, ...]:
    """D_ijkl - D_jikl, D_ijkl - D_ijlk and D_ijkl - D_klij for every index."""
    return tuple(
        d(i, j, k, el) - other
        for i, j, k, el in product(range(2), repeat=4)
        for other in (d(j, i, k, el), d(i, j, el, k), d(k, el, i, j))
    )


def lame_constants() -> tuple[dict[sp.Symbol, sp.Expr], tuple[sp.Eq, ...]]:
    """lambda and mu from a 3D tension test, and the two conditions used, (38)."""
    e11 = sp.Symbol("ε_11", real=True)
    eps = sp.diag(e11, -NU * e11, -NU * e11)  # lateral contraction nu
    sigma = contract(isotropic(LAM, MU), eps)
    conditions = (sp.Eq(sigma[0, 0], E * e11), sp.Eq(sigma[1, 1], 0))
    solved = sp.solve(conditions, (LAM, MU), dict=True)[0]
    # (38) lambda = E nu / ((1 + nu)(1 - 2 nu)), mu = E / (2 (1 + nu))
    readme = {
        LAM: E * NU / ((1 + NU) * (1 - 2 * NU)),
        MU: E / sp.Mul(2, 1 + NU, evaluate=False),
    }
    # the solution in the README's form: the ratio simplifies to 1 when they agree,
    # and a wrong solution would show as a factor in front of the README form
    lame = {key: sp.simplify(solved[key] / readme[key]) * readme[key] for key in readme}
    return lame, conditions


def derive_elasticity() -> Derivation:
    """Isotropic D_ijkl, its symmetries, the tensor form and the Lame constants."""
    i, j, k, el = sp.symbols("i j k l", integer=True)
    d = isotropic(LAM, MU)
    eps = symmetric(EPS_XX, EPS_ZZ, EPS_XZ)
    sigma = contract(d, eps)
    tensor_form = LAM * eps.trace() * sp.eye(2) + 2 * MU * eps
    lame, conditions = lame_constants()
    residuals = _symmetry_residuals(d)
    steps = (
        Step(
            "The isotropic elasticity tensor (37)",
            (sp.Eq(sp.Symbol("D_ijkl"), d(i, j, k, el)),),
            "The only fourth-order tensors with no preferred direction.",
        ),
        Step(
            "Minor and major symmetries",
            (
                sp.Eq(sp.Symbol("D_jikl"), d(j, i, k, el)),
                sp.Eq(sp.Symbol("D_ijlk"), d(i, j, el, k)),
                sp.Eq(sp.Symbol("D_klij"), d(k, el, i, j)),
            ),
            "Swapping i, j, or k, l, or the pairs gives the same terms; "
            "SymPy checks all 16 index sets entry by entry.",
        ),
        Step(
            "Index form equals tensor form",
            (
                sp.Eq(STRESS, sigma, evaluate=False),
                sp.Eq(STRESS, tensor_form, evaluate=False),
            ),
            "sigma_ij = D_ijkl eps_kl is lambda tr(eps) 1 + 2 mu eps.",
        ),
        Step(
            "A tension test in three dimensions",
            conditions,
            "Stretch eps_11 with lateral contraction nu eps_11: sigma_11 = E "
            "eps_11 and the sides are free.",
        ),
        Step(
            "The Lame constants (38)",
            tuple(sp.Eq(key, value) for key, value in lame.items()),
            "mu is part 1's shear modulus G.",
        ),
    )
    return Derivation(
        topic="elasticity",
        title="The isotropic elasticity law",
        steps=steps,
        result={
            "lame": lame,
            "symmetry_residuals": residuals,
            "tensor_form_residual": sp.expand(sigma - tensor_form),
        },
    )


def derive_voigt_energy() -> Derivation:
    """sigma_V^T eps_V equals sigma_ij eps_ij only with gamma = 2 eps_xz, (41)."""
    sigma = symmetric(SIG_XX, SIG_ZZ, SIG_XZ)
    eps = symmetric(EPS_XX, EPS_ZZ, EPS_XZ)
    full = sum(sigma[i, j] * eps[i, j] for i, j in product(range(2), repeat=2))
    sigma_v = sp.Matrix([SIG_XX, SIG_ZZ, SIG_XZ])
    with_two = (sigma_v.T * sp.Matrix([EPS_XX, EPS_ZZ, 2 * EPS_XZ]))[0]
    without_two = (sigma_v.T * sp.Matrix([EPS_XX, EPS_ZZ, EPS_XZ]))[0]
    steps = (
        Step(
            "The double sum",
            (sp.Eq(DOUBLE_SUM, full),),
            "The shear pair appears twice, as xz and as zx.",
        ),
        Step(
            "Voigt with the engineering shear strain (41)",
            (sp.Eq(GAMMA_XZ, 2 * EPS_XZ), sp.Eq(VOIGT_PRODUCT, with_two)),
            "gamma_xz = 2 eps_xz puts the second shear term back.",
        ),
        Step(
            "Without the factor 2",
            (
                sp.Eq(VOIGT_NO_TWO, without_two),
                sp.Eq(DOUBLE_SUM - VOIGT_NO_TWO, sp.expand(full - without_two)),
            ),
            "One shear term is lost: the energy would be wrong.",
        ),
    )
    return Derivation(
        topic="voigt-energy",
        title="Why the Voigt strain carries the factor 2",
        steps=steps,
        result={
            "difference": sp.expand(full - with_two),
            "difference_without_two": sp.expand(full - without_two),
        },
    )
