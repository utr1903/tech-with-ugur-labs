"""Lecture: the exact solutions: the three closed-form fields, typed in SymPy.

Each field is written from its closed form, the same formulas the
README gives, and never read from the numeric side: the tie test holds
these against the lab's hand-written key. G = E / (2 (1 + nu)) is a
symbol in the closed form and replaced in the field; I = b h^3 / 12 is
left as a symbol.
"""

from __future__ import annotations

from collections.abc import Mapping

import sympy as sp

from app.derive.element_symbols import ROOT, G
from app.derive.symbols import NU, SECOND_MOMENT, E, H, L, M, P, X, Z
from app.errors import CaseError

CASES = ("patch", "cantilever-end-moment", "cantilever-end-shear")
FIELD_NAMES = ("u", "w", "sigma_xx", "sigma_zz", "sigma_xz")
# The patch's scale: u = s (x + z/2), w = s (x + z)/2
SCALE = sp.Rational(1, 1000)
SHEAR_MODULUS = E / (2 * (1 + NU))
CURVATURE = M / (E * SECOND_MOMENT)


def _patch() -> dict[str, sp.Expr]:
    """The linear field: constant strain, plane-stress stresses."""
    s = SCALE
    return {
        "u": s * (X + Z / 2),
        "w": s * (X + Z) / 2,
        "sigma_xx": E / (1 - NU**2) * (s + NU * s / 2),
        "sigma_zz": E / (1 - NU**2) * (s / 2 + NU * s),
        "sigma_xz": G * s,
    }


def _end_moment() -> dict[str, sp.Expr]:
    """Pure bending: u = chi x z, w = -chi x^2/2 - nu chi z^2/2."""
    chi = CURVATURE
    return {
        "u": chi * X * Z,
        "w": -chi * X**2 / 2 - NU * chi * Z**2 / 2,
        "sigma_xx": M * Z / SECOND_MOMENT,
        "sigma_zz": sp.S.Zero,
        "sigma_xz": sp.S.Zero,
    }


def _end_shear() -> dict[str, sp.Expr]:
    """Timoshenko and Goodier's cantilever, root constant c."""
    g, ei = G, E * SECOND_MOMENT
    second = SECOND_MOMENT
    return {
        "u": P / ei * (X**2 / 2 - L * X) * Z
        + (NU * P / (6 * ei) - P / (6 * second * g)) * Z**3
        + (P * H**2 / (8 * second * g) - ROOT) * Z,
        "w": -NU * P / (2 * ei) * (X - L) * Z**2
        - P / ei * (X**3 / 6 - L * X**2 / 2)
        + ROOT * X,
        "sigma_xx": P * (X - L) * Z / second,
        "sigma_zz": sp.S.Zero,
        "sigma_xz": P / (2 * second) * (H**2 / 4 - Z**2),
    }


def closed_form(case: str) -> Mapping[str, sp.Expr]:
    """u, w and the three stresses of `case` as written, with G a symbol."""
    builders = {
        "patch": _patch,
        "cantilever-end-moment": _end_moment,
        "cantilever-end-shear": _end_shear,
    }
    if case not in builders:
        raise CaseError(f"unknown case {case!r}; valid cases: {', '.join(CASES)}")
    return builders[case]()


def exact_field(case: str) -> Mapping[str, sp.Expr]:
    """u, w and the stresses of `case` in x and z, G = E / (2 (1 + nu))."""
    return {k: v.subs(G, SHEAR_MODULUS) for k, v in closed_form(case).items()}
