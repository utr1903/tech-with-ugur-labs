"""Lecture: assembly: every element's matrix and vector added into K and f.

The connectivity table says which global rows and columns an element's
entries belong to; the element blocks overlap at shared nodes and add.
"""

from __future__ import annotations

import numpy as np

from app.cases import BarCase
from app.numeric.element import element_load, element_stiffness
from app.numeric.mesh import Mesh
from app.numeric.quadrature import GaussRule


def assemble(
    mesh: Mesh, case: BarCase, rule: GaussRule
) -> tuple[np.ndarray, np.ndarray]:
    """The global stiffness matrix K and load vector f, before any support."""
    count = len(mesh.nodes)
    k = np.zeros((count, count))
    f = np.zeros(count)
    for connectivity in mesh.elements:
        x_left = float(mesh.nodes[connectivity[0]])
        x_right = float(mesh.nodes[connectivity[-1]])
        k_e = element_stiffness(x_left, x_right, mesh.order, case.stiffness, rule)
        f_e = element_load(x_left, x_right, mesh.order, case.load, rule)
        for a, row in enumerate(connectivity):
            # (24) f = sum_e Z_e^T f_e: local entry a lands on global node row
            f[row] += f_e[a]
            for b, column in enumerate(connectivity):
                # (24) K = sum_e Z_e^T k_e Z_e: local (a, b) lands on (row, column)
                k[row, column] += k_e[a, b]
    # The end force P is a point load: it acts on the last node only.
    f[count - 1] += case.end_force
    return k, f
