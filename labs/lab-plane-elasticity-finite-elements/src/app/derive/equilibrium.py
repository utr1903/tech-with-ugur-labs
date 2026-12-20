"""Lecture: equilibrium: force and moment balance of a small element.

The element is the rectangle [x_0, x_0 + dx] x [z_0, z_0 + dz] of
width b. Stress is not assumed symmetric: sigma_xz and sigma_zx are two
fields until the moment balance makes them equal. The force balance is
exact for any element (each face difference is the integral of a
derivative); the moment balance uses the first-order field, which is
all that survives as the element shrinks.
"""

from __future__ import annotations

from itertools import product

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import SIG_XZ, B, X, Z, axis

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


def _moment_per_area() -> sp.Expr:
    """Moment about the centre over b dx dz, as dx and dz go to zero."""
    values = {(0, 0): sp.Symbol("σ_xx"), (1, 1): sp.Symbol("σ_zz")}
    values |= {(0, 1): SIG_XZ, (1, 0): SIG_ZX}
    field = {
        (i, j): values[i, j]
        + sp.Symbol(f"g_{axis(i)}{axis(j)}") * X
        + sp.Symbol(f"k_{axis(i)}{axis(j)}") * Z
        for i, j in product(range(2), repeat=2)
    }
    r_x, r_z = X - DX / 2, Z - DZ / 2  # arm from the element's centre

    def moment(t_x: sp.Expr, t_z: sp.Expr) -> sp.Expr:
        """r_z t_x - r_x t_z, the moment of a traction about the centre."""
        return r_z * t_x - r_x * t_z

    faces = (
        sp.integrate(moment(field[0, 0], field[1, 0]).subs(X, DX), (Z, 0, DZ))
        - sp.integrate(moment(field[0, 0], field[1, 0]).subs(X, 0), (Z, 0, DZ))
        + sp.integrate(moment(field[0, 1], field[1, 1]).subs(Z, DZ), (X, 0, DX))
        - sp.integrate(moment(field[0, 1], field[1, 1]).subs(Z, 0), (X, 0, DX))
    )
    return sp.expand(sp.cancel(faces / (DX * DZ))).subs({DX: 0, DZ: 0})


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
            tuple(sp.Eq(_face_sum(i), 0) for i in range(2)),
            "Each pair of opposite faces gives a difference; the body force adds.",
        ),
        Step(
            "Each face difference is an integral of a derivative",
            tuple(sp.Eq(_face_sum(i), volume[i]) for i in range(2)),
            "SymPy integrates every d/dx and d/dz term back to its faces: "
            "the differences are all zero.",
        ),
        Step(
            "Equilibrium (35)",
            tuple(sp.Eq(e, 0) for e in equations),
            "The integral is zero over every element, however small, "
            "so the integrand is zero.",
        ),
        Step(
            "Moment balance about the centre",
            (sp.Eq(sp.Symbol("moment") / (B * DX * DZ), moment), sp.Eq(SIG_XZ, SIG_ZX)),
            "Divided by the area the moment tends to this; it must be zero, "
            "so the stress is symmetric.",
        ),
    )
    return Derivation(
        topic="equilibrium",
        title="Equilibrium of a small element",
        steps=steps,
        result={
            "equilibrium": equations,
            "face_residuals": _face_residuals(),
            "moment": moment,
            "shear_values": (SIG_XZ, SIG_ZX),
        },
    )
