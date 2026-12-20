"""Step 9, the solver: Cholesky factorisation and two substitutions.

A symmetric positive definite K is written K = C C^T with C lower
triangular; then K d = f is solved by two triangular sweeps.
"""

from __future__ import annotations

import math

import numpy as np

from app.errors import NotPositiveDefiniteError

# A pivot at or below this fraction of its diagonal entry is rounding noise
# around zero, as a singular matrix leaves it, and is refused.
PIVOT_TOLERANCE = 1e-12


def factor(k: np.ndarray) -> np.ndarray:
    """The lower triangular C with K = C C^T; a 0 x 0 matrix gives 0 x 0."""
    size = k.shape[0]
    c = np.zeros((size, size))
    for j in range(size):
        pivot = k[j, j]
        for m in range(j):
            pivot -= c[j, m] * c[j, m]
        if pivot <= PIVOT_TOLERANCE * k[j, j]:
            raise NotPositiveDefiniteError(j + 1)
        # (26) C_jj = sqrt(K_jj - sum_{m<j} C_jm^2)
        c[j, j] = math.sqrt(pivot)
        for i in range(j + 1, size):
            entry = k[i, j]
            for m in range(j):
                entry -= c[i, m] * c[j, m]
            # (26) C_ij = (K_ij - sum_{m<j} C_im C_jm) / C_jj
            c[i, j] = entry / c[j, j]
    return c


def forward(c: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Solves C y = f from the top row down."""
    size = c.shape[0]
    y = np.zeros(size)
    for i in range(size):
        value = f[i]
        for m in range(i):
            value -= c[i, m] * y[m]
        # (27) C y = f, forward: y_i = (f_i - sum_{m<i} C_im y_m) / C_ii
        y[i] = value / c[i, i]
    return y


def backward(c: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Solves C^T d = y from the bottom row up."""
    size = c.shape[0]
    d = np.zeros(size)
    for i in range(size - 1, -1, -1):
        value = y[i]
        for m in range(i + 1, size):
            value -= c[m, i] * d[m]
        # (27) C^T d = y, backward: d_i = (y_i - sum_{m>i} C_mi d_m) / C_ii
        d[i] = value / c[i, i]
    return d
