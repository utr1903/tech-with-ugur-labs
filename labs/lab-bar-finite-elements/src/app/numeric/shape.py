"""Lecture: the reference element and shape functions: degrees 1 and 2.

Local nodes run left to right: xi = -1, (0,) 1. Each function is 1 at its
own node and 0 at the others, and together they sum to 1.
"""

from __future__ import annotations

from app.errors import MeshError

# What each element degree is called when a step prints it.
DEGREE_NAMES = {1: "linear", 2: "quadratic"}


def bad_degree(order: int) -> MeshError:
    """The one failure for a degree the lab has no element for."""
    return MeshError(f"the element degree must be 1 or 2, not {order}")


def shape_values(order: int, xi: float) -> tuple[float, ...]:
    """The shape functions psi_a(xi) of an element of degree `order`."""
    if order == 1:
        # (19) psi_1 = (1 - xi)/2, psi_2 = (1 + xi)/2
        return ((1 - xi) / 2, (1 + xi) / 2)
    if order == 2:
        # (20) psi_1 = xi (xi - 1)/2, psi_2 = 1 - xi^2, psi_3 = xi (xi + 1)/2
        return (xi * (xi - 1) / 2, 1 - xi * xi, xi * (xi + 1) / 2)
    raise bad_degree(order)


def shape_slopes(order: int, xi: float) -> tuple[float, ...]:
    """The slopes d psi_a / d xi of the shape functions at `xi`."""
    if order == 1:
        # (19) differentiated: -1/2, 1/2
        return (-0.5, 0.5)
    if order == 2:
        # (20) differentiated: xi - 1/2, -2 xi, xi + 1/2
        return (xi - 0.5, -2 * xi, xi + 0.5)
    raise bad_degree(order)
