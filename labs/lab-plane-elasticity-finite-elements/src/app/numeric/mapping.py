"""Lecture: the Jacobian mapping from the reference element to the mesh."""

from __future__ import annotations

import numpy as np

from app.errors import MeshError
from app.numeric.shape import Q4_NODES, shape_gradients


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
    """The gradients d psi_a / d x_i at `xi` and det J, refusing det J <= 0.

    `element_index` counts from 0; the message counts from 1, as the
    printed tables do.
    """
    grads_ref = shape_gradients(element, xi)
    j = jacobian(coords, grads_ref)
    det = determinant(j)
    if det <= 0:
        raise MeshError(f"element {element_index + 1}: det J = {det:.3g} <= 0")
    j_inv = inverse(j)
    grads = np.zeros((grads_ref.shape[0], 2))
    for a in range(grads_ref.shape[0]):
        for i in range(2):
            for k in range(2):
                grads[a, i] += j_inv[k, i] * grads_ref[a, k]  # (49)
    return grads, det


def check_orientation(
    coords: np.ndarray, element: str, *, element_index: int = 0
) -> None:
    """Refuses an element whose det J is not positive everywhere inside it.

    For T3, det J is constant, so one point decides. For Q4, det J is
    bilinear in (xi1, xi2), and a bilinear function on the square is
    positive everywhere exactly when it is positive at the four
    corners, so the corners decide, whatever Gauss rule is used.
    """
    points = ((0.0, 0.0),) if element == "t3" else tuple(Q4_NODES)
    for xi in points:
        physical_gradients(coords, element, xi, element_index=element_index)
