"""Lecture: supports and reactions: which unknowns are free and which are fixed.

Fixed nodes have u = 0, so their columns drop out of the equations; their
rows are kept to compute the reactions afterwards.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.cases import BarCase
from app.numeric.mesh import Mesh


@dataclass(frozen=True)
class Partition:
    """Global node numbers split into free and fixed, each in increasing order."""

    free: tuple[int, ...]
    fixed: tuple[int, ...]


def partition(mesh: Mesh, case: BarCase) -> Partition:
    """The bar is fixed at x = 0, and also at x = L when the case says so."""
    last = len(mesh.nodes) - 1
    fixed = (0, last) if case.fixed_right else (0,)
    free = tuple(node for node in range(last + 1) if node not in fixed)
    return Partition(free=free, fixed=fixed)


def free_block(
    k: np.ndarray, f: np.ndarray, part: Partition
) -> tuple[np.ndarray, np.ndarray]:
    """The rows and columns of K and the entries of f that belong to free nodes."""
    size = len(part.free)
    k_free = np.zeros((size, size))
    f_free = np.zeros(size)
    for i, row in enumerate(part.free):
        f_free[i] = f[row]
        for j, column in enumerate(part.free):
            k_free[i, j] = k[row, column]
    return k_free, f_free
