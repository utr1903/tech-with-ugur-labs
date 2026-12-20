"""Lecture: equilibrium: force and moment balance of a small element.

The element is the rectangle [x_0, x_0 + dx] x [z_0, z_0 + dz] of
width b. Stress is not assumed symmetric: sigma_xz and sigma_zx are two
fields until the moment balance makes them equal. The force balance is
exact for any element (each face difference is the integral of a
derivative); the moment balance uses the first-order field, which is
all that survives as the element shrinks.
"""

from __future__ import annotations

import sympy as sp

from app.derive.display import plain
from app.derive.model import Derivation, Step
from app.derive.symbols import (
    FACE_NAMES,
    MOMENT,
    SIG_XX,
    SIG_XZ,
    SIG_ZZ,
    B,
    X,
    Z,
    axis,
)

# sigma_ij(x, z): component i of the traction on a face with normal j
STRESS_FIELD = tuple(
    tuple(sp.Function(f"σ_{axis(i)}{axis(j)}")(X, Z) for j in range(2))
    for i in range(2)
)
BETA = (sp.Function("β_x")(X, Z), sp.Function("β_z")(X, Z))
X0, Z0 = sp.symbols("x_0 z_0", real=True)
DX, DZ = sp.symbols("Δx Δz", positive=True)
SIG_ZX = sp.Symbol("σ_zx", real=True)
TRACTION = sp.Symbol("t")
# The force on the element in x and in z
FORCES = (sp.Symbol("F_x"), sp.Symbol("F_z"))
NORMAL = sp.Matrix(sp.symbols("m_x m_z", real=True))


def _face_sum(i: int) -> sp.Expr:
    """Force i on the four faces plus the body force, over the element."""
    s_x, s_z = STRESS_FIELD[i]
    return B * (
        sp.Integral(s_x.subs(X, X0 + DX) - s_x.subs(X, X0), (Z, Z0, Z0 + DZ))
        + sp.Integral(s_z.subs(Z, Z0 + DZ) - s_z.subs(Z, Z0), (X, X0, X0 + DX))
        + sp.Integral(BETA[i], (X, X0, X0 + DX), (Z, Z0, Z0 + DZ))
    )


def _face_residuals() -> tuple[sp.Expr, ...]:
    """Each face difference minus the integral of its derivative: all zero."""
    found = []
    for i in range(2):
        s_x, s_z = STRESS_FIELD[i]
        across_x = sp.integrate(sp.Derivative(s_x, X), (X, X0, X0 + DX))
        across_z = sp.integrate(sp.Derivative(s_z, Z), (Z, Z0, Z0 + DZ))
        found.append(sp.expand(across_x - (s_x.subs(X, X0 + DX) - s_x.subs(X, X0))))
        found.append(sp.expand(across_z - (s_z.subs(Z, Z0 + DZ) - s_z.subs(Z, Z0))))
    return tuple(found)


def _arm_moment(t_x: sp.Expr, t_z: sp.Expr) -> sp.Expr:
    """r_z t_x - r_x t_z: the moment of a traction about the element's centre."""
    r_x, r_z = X - DX / 2, Z - DZ / 2
    return r_z * t_x - r_x * t_z


def _face_moments(field: dict[tuple[int, int], sp.Expr]) -> tuple[sp.Expr, ...]:
    """Moments of the four faces' tractions, +x, -x, +z, -z, times b."""
    on_x = _arm_moment(field[0, 0], field[1, 0])
    on_z = _arm_moment(field[0, 1], field[1, 1])
    return tuple(
        sp.expand(B * face)
        for face in (
            sp.integrate(on_x.subs(X, DX), (Z, 0, DZ)),
            -sp.integrate(on_x.subs(X, 0), (Z, 0, DZ)),
            sp.integrate(on_z.subs(Z, DZ), (X, 0, DX)),
            -sp.integrate(on_z.subs(Z, 0), (X, 0, DX)),
        )
    )


def _constant_field() -> dict[tuple[int, int], sp.Expr]:
    """The stress at the element, sigma_xz and sigma_zx kept apart."""
    return {(0, 0): SIG_XX, (1, 1): SIG_ZZ, (0, 1): SIG_XZ, (1, 0): SIG_ZX}


def _moment_per_area() -> sp.Expr:
    """Moment over b dx dz as dx, dz go to 0, with first-order stress terms."""
    field = {
        (i, j): value
        + sp.Symbol(f"g_{axis(i)}{axis(j)}") * X
        + sp.Symbol(f"k_{axis(i)}{axis(j)}") * Z
        for (i, j), value in _constant_field().items()
    }
    per_area = sp.cancel(sum(_face_moments(field)) / (B * DX * DZ))
    return sp.expand(per_area).subs({DX: 0, DZ: 0})


def derive_equilibrium() -> Derivation:
    """Force balance gives (35) sigma_ij,j + beta_i = 0, moment balance symmetry."""
    sigma = sp.Matrix(STRESS_FIELD)
    normals = sp.Tuple(*(sp.Tuple(*n) for n in ((1, 0), (-1, 0), (0, 1), (0, -1))))
    # (35) sigma_ij,j + beta_i = 0
    equations = tuple(
        sp.diff(STRESS_FIELD[i][0], X) + sp.diff(STRESS_FIELD[i][1], Z) + BETA[i]
        for i in range(2)
    )
    volume = tuple(
        B * sp.Integral(e, (X, X0, X0 + DX), (Z, Z0, Z0 + DZ)) for e in equations
    )
    moment = _moment_per_area()
    faces = _face_moments(_constant_field())
    symmetry = sp.Eq(SIG_ZX, sp.solve(sp.Eq(moment, 0), SIG_ZX)[0])
    steps = (
        Step(
            "The traction on a face (36)",
            (
                sp.Eq(
                    TRACTION, sp.MatMul(sigma, NORMAL, evaluate=False), evaluate=False
                ),
                sp.Eq(sp.Symbol("m"), normals, evaluate=False),
            ),
            "t_i = sigma_ij m_j; the four faces have m = +x, -x, +z, -z.",
        ),
        Step(
            "Force balance of the element",
            tuple(sp.Eq(FORCES[i], _face_sum(i)) for i in range(2)),
            "Each pair of opposite faces gives a difference; the body force adds. "
            "In equilibrium F_x = F_z = 0.",
        ),
        Step(
            "Each face difference is an integral of a derivative",
            tuple(sp.Eq(FORCES[i], volume[i]) for i in range(2)),
            "SymPy integrates every d/dx and d/dz term back to its faces: the "
            "two forms of F_x, and of F_z, differ by zero.",
        ),
        Step(
            "Equilibrium (35)",
            tuple(sp.Eq(e, 0) for e in equations),
            "The integral is zero over every element, however small, "
            "so the integrand is zero.",
        ),
        Step(
            "The moments of the four faces about the centre",
            (sp.Eq(sp.Tuple(*FACE_NAMES), sp.Tuple(*faces), evaluate=False),),
            "Faces +x, -x, +z, -z with the stress at the element; the normal "
            "stresses act through the centre on average and drop out.",
        ),
        Step(
            "Moment balance",
            (sp.Eq(MOMENT / (B * DX * DZ), moment), symmetry),
            "Per unit area as the element shrinks: the stress gradients and the "
            "body force add moments of order dx dz times dx or dz, which vanish "
            "in the limit. The moment must be zero, which solves to the symmetry.",
        ),
    )
    return Derivation(
        topic="equilibrium",
        title="Equilibrium of a small element",
        steps=tuple(
            Step(s.title, tuple(plain(e) for e in s.equations), s.note) for s in steps
        ),
        result={
            "equilibrium": equations,
            "face_residuals": _face_residuals(),
            "moment": moment,
            "shear_values": (SIG_XZ, SIG_ZX),
            "face_moments": faces,
            "element_size": (DX, DZ),
            "symmetry": symmetry,
        },
    )
