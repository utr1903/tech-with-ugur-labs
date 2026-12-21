"""Cantilever, end moment: exact solution, pure bending. Written by hand.

Exact solution of one of the lab's load cases, for checking numerical methods.
Needs only the standard library.

x runs from the root, z points down from the centroid; u is the displacement
along x, w along z. Plane stress. M is the bending moment, positive when it
puts the top (z < 0) in compression; sigma_xx = M z / I, I = b h^3 / 12.
The field is exact up to a rigid-body motion; this one has u = w = 0 at the
root centroid and w_x = 0 there. chi = M / (E I) is the curvature.
"""

from __future__ import annotations

PARAMETERS = ("E", "nu", "I", "M")


def u(x: float, z: float, *, E: float, nu: float, I: float, M: float) -> float:
    """Displacement u = chi x z along x."""
    return M / (E * I) * x * z


def w(x: float, z: float, *, E: float, nu: float, I: float, M: float) -> float:
    """Displacement w = -chi x^2 / 2 - nu chi z^2 / 2 along z (down)."""
    chi = M / (E * I)
    return -chi * x**2 / 2 - nu * chi * z**2 / 2


def sigma_xx(x: float, z: float, *, E: float, nu: float, I: float, M: float) -> float:
    """Normal stress sigma_xx = M z / I."""
    return M * z / I


def sigma_zz(x: float, z: float, *, E: float, nu: float, I: float, M: float) -> float:
    """Normal stress sigma_zz, zero."""
    return 0.0


def sigma_xz(x: float, z: float, *, E: float, nu: float, I: float, M: float) -> float:
    """Shear stress sigma_xz, zero."""
    return 0.0
