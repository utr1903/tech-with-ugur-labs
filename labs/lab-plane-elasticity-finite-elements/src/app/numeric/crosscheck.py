"""Lecture: Cholesky: the outside opinion, NumPy's own solver, used only to compare.

The only module that may call a NumPy routine doing the arithmetic of a
step; the hand-written solver is checked against it, never built on it.
"""

from __future__ import annotations

import numpy as np


def numpy_solve(k: np.ndarray, f: np.ndarray) -> np.ndarray:
    """K d = f solved by NumPy; a 0 x 0 system gives an empty vector."""
    if k.shape[0] == 0:
        return np.zeros(0)
    return np.asarray(np.linalg.solve(k, f))


def numpy_cholesky(k: np.ndarray) -> np.ndarray:
    """The lower Cholesky factor of K by NumPy; 0 x 0 gives 0 x 0."""
    if k.shape[0] == 0:
        return np.zeros((0, 0))
    return np.asarray(np.linalg.cholesky(k))


def null_count(k: np.ndarray, relative: float) -> int:
    """How many eigenvalues of the symmetric K lie below `relative` of the largest."""
    values = np.linalg.eigvalsh(k)
    return int(sum(1 for value in values if value < relative * values[-1]))
