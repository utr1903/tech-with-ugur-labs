"""Cantilever, end shear: exact solution, Timoshenko and Goodier. By hand.

Exact solution of one of the lab's load cases, for checking numerical methods.
Needs only the standard library.

x runs from the root (x = 0) to the free end (x = L); z points down from the
centroid, -h/2 <= z <= h/2; u is the displacement along x, w along z. Plane
stress. P is the parabolic end shear on x = L, positive along +z; sigma_xz
is positive when it points along +z on the face whose outward normal is +x.
I = b h^3 / 12 and G = E / (2 (1 + nu)). `root` is the constant c of the
rigid-body motion: 0 gives u = w = w_x = 0 at the root centroid, and
P h^2 / (8 I G) gives u_z = 0 there. The tip deflection at the centroid is
w(L, 0) = P L^3 / (3 E I) + c L.
"""

from __future__ import annotations

PARAMETERS = ("E", "nu", "I", "P", "L", "h", "root")


def u(
    x: float,
    z: float,
    *,
    E: float,
    nu: float,
    I: float,
    P: float,
    L: float,
    h: float,
    root: float,
) -> float:
    """Displacement u along x."""
    g = E / (2 * (1 + nu))
    return (
        P / (E * I) * (x**2 / 2 - L * x) * z
        + (nu * P / (6 * E * I) - P / (6 * I * g)) * z**3
        + (P * h**2 / (8 * I * g) - root) * z
    )


def w(
    x: float,
    z: float,
    *,
    E: float,
    nu: float,
    I: float,
    P: float,
    L: float,
    h: float,
    root: float,
) -> float:
    """Displacement w along z (down)."""
    return (
        -nu * P / (2 * E * I) * (x - L) * z**2
        - P / (E * I) * (x**3 / 6 - L * x**2 / 2)
        + root * x
    )


def sigma_xx(
    x: float,
    z: float,
    *,
    E: float,
    nu: float,
    I: float,
    P: float,
    L: float,
    h: float,
    root: float,
) -> float:
    """Normal stress sigma_xx = P (x - L) z / I."""
    return P * (x - L) * z / I


def sigma_zz(
    x: float,
    z: float,
    *,
    E: float,
    nu: float,
    I: float,
    P: float,
    L: float,
    h: float,
    root: float,
) -> float:
    """Normal stress sigma_zz, zero."""
    return 0.0


def sigma_xz(
    x: float,
    z: float,
    *,
    E: float,
    nu: float,
    I: float,
    P: float,
    L: float,
    h: float,
    root: float,
) -> float:
    """Shear stress sigma_xz = P (h^2 / 4 - z^2) / (2 I)."""
    return P / (2 * I) * (h**2 / 4 - z**2)
