"""Patch: exact solution, a linear displacement field. Written by hand.

Exact solution of one of the lab's load cases, for checking numerical methods.
Needs only the standard library.

x runs along the width and z points down; u is the displacement along x, w
the displacement along z. Plane stress. Stresses follow from Hooke's law
with the strains eps_xx = u_x, eps_zz = w_z and gamma_xz = u_z + w_x, so
sigma_xz is the shear stress G gamma_xz, positive when gamma_xz is.
"""

from __future__ import annotations

PARAMETERS = ("E", "nu")

# The patch field is u = 1e-3 (x + z/2), w = 1e-3 (x + z)/2, so the strains
# are constant: eps_xx = 1e-3, eps_zz = 5e-4, gamma_xz = 1e-3.
SCALE = 1e-3


def u(x: float, z: float, *, E: float, nu: float) -> float:
    """Displacement u along x at (x, z)."""
    return SCALE * (x + z / 2)


def w(x: float, z: float, *, E: float, nu: float) -> float:
    """Displacement w along z (down) at (x, z)."""
    return SCALE * (x + z) / 2


def sigma_xx(x: float, z: float, *, E: float, nu: float) -> float:
    """Normal stress sigma_xx, plane stress."""
    return E / (1 - nu**2) * (SCALE + nu * SCALE / 2)


def sigma_zz(x: float, z: float, *, E: float, nu: float) -> float:
    """Normal stress sigma_zz, plane stress."""
    return E / (1 - nu**2) * (SCALE / 2 + nu * SCALE)


def sigma_xz(x: float, z: float, *, E: float, nu: float) -> float:
    """Shear stress sigma_xz = G gamma_xz with G = E / (2 (1 + nu))."""
    return E / (2 * (1 + nu)) * SCALE
