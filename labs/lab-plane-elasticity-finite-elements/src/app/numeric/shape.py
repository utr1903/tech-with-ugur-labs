"""Lecture: shape functions of the three-node triangle and the four-node square.

Both live on a reference element with coordinates (xi1, xi2): the
triangle (0, 0), (1, 0), (0, 1) and the square [-1, 1] x [-1, 1].
"""

from __future__ import annotations

import numpy as np

from app.errors import CaseError

ELEMENTS = ("t3", "q4")
Q4_NODES = ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))


def check_element(element: str) -> None:
    """Refuses an element name the lab does not have."""
    if element not in ELEMENTS:
        raise CaseError(
            f"unknown element {element!r}; the lab has {', '.join(ELEMENTS)}"
        )


def shape_values(element: str, xi: tuple[float, float]) -> tuple[float, ...]:
    """The shape functions psi_a at the reference point `xi`."""
    check_element(element)
    if element == "t3":
        return (1 - xi[0] - xi[1], xi[0], xi[1])  # (45)
    return tuple((1 + s * xi[0]) * (1 + t * xi[1]) / 4 for s, t in Q4_NODES)  # (47)


def shape_gradients(element: str, xi: tuple[float, float]) -> np.ndarray:
    """The reference gradients, row a = (d psi_a / d xi1, d psi_a / d xi2)."""
    check_element(element)
    if element == "t3":
        return np.array([[-1.0, -1.0], [1.0, 0.0], [0.0, 1.0]])  # (45)
    grads = np.zeros((4, 2))
    for a, (s, t) in enumerate(Q4_NODES):
        grads[a, 0] = s * (1 + t * xi[1]) / 4  # (47)
        grads[a, 1] = t * (1 + s * xi[0]) / 4  # (47)
    return grads
