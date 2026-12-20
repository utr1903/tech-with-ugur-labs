"""The symbols of the element half of the lecture: nodes, sides, rules, loads.

Used by the derivations from the shape functions on. Node a of an
element sits at (x_a, z_a); a rectangle has sides ell_x and ell_z. A
line rule keeps part 2's names xi_k and omega_k; a rule over an area
numbers its points with an upper index (c), as the README does.
"""

from __future__ import annotations

import sympy as sp

from app.derive.symbols import XI1, XI2

# The coordinate along an edge or a line rule, part 2's xi
XI = sp.Symbol("ξ", real=True)
REFERENCE = (XI1, XI2)

# Element sides, an edge length, the element area, the locking ratio
ELL_X = sp.Symbol("ℓ_x", positive=True)
ELL_Z = sp.Symbol("ℓ_z", positive=True)
ELL = sp.Symbol("ℓ", positive=True)
AREA_E = sp.Symbol("A_e", positive=True)
ZETA = sp.Symbol("ζ", positive=True)
# Shear modulus, section area and the constant of the root condition
G = sp.Symbol("G", positive=True)
AREA = sp.Symbol("A", positive=True)
ROOT = sp.Symbol("c", real=True)
# Prescribed traction and body force, constant over an element
BETA_X = sp.Symbol("β_x", real=True)
BETA_Z = sp.Symbol("β_z", real=True)
BETA = (BETA_X, BETA_Z)


def node_x(a: int) -> sp.Symbol:
    """The x coordinate x_a of node a."""
    return sp.Symbol(f"x_{a}", real=True)


def node_z(a: int) -> sp.Symbol:
    """The z coordinate z_a of node a."""
    return sp.Symbol(f"z_{a}", real=True)


def shape(a: int) -> sp.Symbol:
    """The shape function psi_a, named in a step's left-hand side."""
    return sp.Symbol(f"ψ_{a}")


def line_point(k: int) -> sp.Symbol:
    """The point xi_k of a line rule (part 2's name)."""
    return sp.Symbol(f"ξ_{k}", real=True)


def line_weight(k: int) -> sp.Symbol:
    """The weight omega_k of a line rule (part 2's name)."""
    return sp.Symbol(f"ω_{k}", real=True)


def area_point(c: int, i: int) -> sp.Symbol:
    """Coordinate xi_i of point (c) of a rule over an area."""
    return sp.Symbol(f"ξ_{i}^({c})", real=True)


def area_weight(c: int) -> sp.Symbol:
    """The weight omega^(c) of point (c) of a rule over an area."""
    return sp.Symbol(f"ω^({c})", real=True)


def traction(i: str, a: int) -> sp.Symbol:
    """The prescribed traction component tbar_i at node a of an edge."""
    return sp.Symbol(f"tbar_{i}{a}", real=True)


def dof_column(n_nodes: int) -> sp.Matrix:
    """The element column d_e = [u_1, w_1, u_2, w_2, ...] of nodal values."""
    names: list[sp.Symbol] = []
    for a in range(1, n_nodes + 1):
        names.extend((sp.Symbol(f"u_{a}", real=True), sp.Symbol(f"w_{a}", real=True)))
    return sp.Matrix(names)
