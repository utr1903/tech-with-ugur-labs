"""Lecture: Galerkin and the matrix B: from nodal values to the strain column.

Shared by the T3 and Q4 derivations: the map from reference to physical
gradients, the 3 x 2n matrix B with eps_V = B d_e, and the plane-stress
D in E and nu, taken from the plane-stress derivation.
"""

from __future__ import annotations

from functools import cache

import sympy as sp

from app.derive.element_symbols import REFERENCE, node_x, node_z
from app.derive.plane import derive_plane_stress


@cache
def plane_stress_d() -> sp.Matrix:
    """D of (39) written in E and nu."""
    d: sp.Matrix = derive_plane_stress().result["D_in_E_nu"]
    return d


def node_coordinates(n_nodes: int) -> sp.Matrix:
    """Row a = (x_a, z_a), the symbolic nodes of an element."""
    return sp.Matrix([[node_x(a), node_z(a)] for a in range(1, n_nodes + 1)])


def jacobian(coords: sp.Matrix, psi: tuple[sp.Expr, ...]) -> sp.Matrix:
    """J_ij = d x_i / d xi_j of the map x_i = sum_a psi_a x_i^a."""
    # (48) x_i = sum_a psi_a x_i^a, J_ij = d x_i / d xi_j
    position = [sum(f * coords[a, i] for a, f in enumerate(psi)) for i in range(2)]
    return sp.Matrix(2, 2, lambda i, j: sp.diff(position[i], REFERENCE[j]))


def physical_gradients(reference: sp.Matrix, j: sp.Matrix) -> sp.Matrix:
    """Row a = (psi_a,x, psi_a,z) = (d psi_a / d xi_j)(J^-1)_ji, (49)."""
    # (49) psi_a,i = (d psi_a / d xi_j) (J^-1)_ji
    return (reference * j.inv()).applyfunc(sp.cancel)


def b_matrix(gradients: sp.Matrix) -> sp.Matrix:
    """B of eps_V = B d_e: per node the columns [psi_x 0 psi_z], [0 psi_z psi_x]."""
    columns: list[sp.Matrix] = []
    for a in range(gradients.rows):
        gx, gz = gradients[a, 0], gradients[a, 1]
        # (43) eps_V = B d_e
        columns.extend((sp.Matrix([gx, 0, gz]), sp.Matrix([0, gz, gx])))
    return sp.Matrix.hstack(*columns)
