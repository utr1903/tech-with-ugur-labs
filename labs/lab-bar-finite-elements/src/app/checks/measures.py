"""Lecture: Cholesky, measured: the plain numbers the solver and unsupported checks use.

Each is a loop over a matrix or an array, so the check says exactly what
it computed.
"""

from __future__ import annotations

import numpy as np


def largest(matrix: np.ndarray) -> float:
    """The largest absolute entry; 0 for an empty array."""
    return float(np.abs(matrix).max()) if matrix.size else 0.0


def asymmetry(k: np.ndarray) -> float:
    """The largest |K_ij - K_ji|, by comparing entry by entry."""
    worst = 0.0
    for i in range(k.shape[0]):
        for j in range(i):
            worst = max(worst, abs(float(k[i, j] - k[j, i])))
    return worst


def null_sum(k: np.ndarray) -> float:
    """Largest entry of K times the vector of ones, relative to max|K|."""
    worst = 0.0
    for i in range(k.shape[0]):
        row = 0.0
        for j in range(k.shape[1]):
            row += float(k[i, j])
        worst = max(worst, abs(row))
    return worst / largest(k)
