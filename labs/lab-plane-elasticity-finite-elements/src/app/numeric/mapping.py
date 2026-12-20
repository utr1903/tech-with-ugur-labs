"""Lecture: the Jacobian mapping from the reference element to the mesh."""

from __future__ import annotations

import numpy as np

from app.errors import MeshError
from app.numeric.shape import shape_gradients


def jacobian(coords: np.ndarray, grads_ref: np.ndarray) -> np.ndarray:
    """J_ij = sum_a x_i^a d psi_a / d xi_j; coords[a] = (x, z) of node a."""
    j = np.zeros((2, 2))
    for i in range(2):
        for k in range(2):
            for a in range(coords.shape[0]):
                j[i, k] += coords[a, i] * grads_ref[a, k]  # (48)
    return j


def determinant(j: np.ndarray) -> float:
    """det J of a 2 x 2 matrix, written out."""
    return float(j[0, 0] * j[1, 1] - j[0, 1] * j[1, 0])


def inverse(j: np.ndarray) -> np.ndarray:
    """The inverse of a 2 x 2 matrix, written out; det J must not be zero."""
    det = determinant(j)
    inv = np.zeros((2, 2))
    inv[0, 0] = j[1, 1] / det
    inv[0, 1] = -j[0, 1] / det
    inv[1, 0] = -j[1, 0] / det
    inv[1, 1] = j[0, 0] / det
    return inv


def physical_gradients(
    coords: np.ndarray,
    element: str,
    xi: tuple[float, float],
    *,
    element_index: int = 0,
) -> tuple[np.ndarray, float]:
    """The gradients d psi_a / d x_i at `xi` and det J, refusing det J <= 0."""
    grads_ref = shape_gradients(element, xi)
    j = jacobian(coords, grads_ref)
    det = determinant(j)
    if det <= 0:
        raise MeshError(f"element {element_index}: det J = {det:.3g} <= 0")
    j_inv = inverse(j)
    grads = np.zeros((grads_ref.shape[0], 2))
    for a in range(grads_ref.shape[0]):
        for i in range(2):
            for k in range(2):
                grads[a, i] += j_inv[k, i] * grads_ref[a, k]  # (49)
    return grads, det
