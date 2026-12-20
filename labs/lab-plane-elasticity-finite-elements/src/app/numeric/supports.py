"""Lecture: supports and reactions: prescribed dofs, the free block, the forces.

A prescribed dof keeps its row (for the reaction) but leaves the
unknowns; its value moves to the right-hand side.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Partition:
    """Global dofs split into free and fixed, each in increasing order."""

    free: tuple[int, ...]
    fixed: tuple[int, ...]


def partition(size: int, prescribed: Mapping[int, float]) -> Partition:
    """The fixed dofs are the prescribed ones; every other dof is free."""
    fixed = tuple(sorted(prescribed))
    free = tuple(dof for dof in range(size) if dof not in prescribed)
    return Partition(free=free, fixed=fixed)


def free_block(
    k: np.ndarray, f: np.ndarray, part: Partition, prescribed: Mapping[int, float]
) -> tuple[np.ndarray, np.ndarray]:
    """K_ff and f_f - K_fp d_p."""
    size = len(part.free)
    k_free = np.zeros((size, size))
    rhs = np.zeros(size)
    for i, row in enumerate(part.free):
        value = f[row]
        for p in part.fixed:
            value -= k[row, p] * prescribed[p]  # (53) f_f - K_fp d_p
        rhs[i] = value
        for j, column in enumerate(part.free):
            k_free[i, j] = k[row, column]
    return k_free, rhs


def reactions(
    k: np.ndarray, f: np.ndarray, d: np.ndarray, part: Partition
) -> np.ndarray:
    """r = K_r d - f_r at the fixed dofs: the force the support puts on the node."""
    r = np.zeros(len(part.fixed))
    for i, row in enumerate(part.fixed):
        total = -f[row]
        for column in range(k.shape[1]):
            total += k[row, column] * d[column]
        r[i] = total  # (25)
    return r
