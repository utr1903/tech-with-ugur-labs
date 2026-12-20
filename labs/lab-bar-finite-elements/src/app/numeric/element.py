"""Lecture: element matrices: the stiffness matrix and the load vector of one element by
quadrature.

Each Gauss point xi_k is mapped to the bar by (18); EA and q are read
there and the products are summed in loops.
"""

from __future__ import annotations

import numpy as np

from app.numeric.poly import Poly, evaluate
from app.numeric.quadrature import GaussRule
from app.numeric.shape import shape_slopes, shape_values


def _coordinate(x_left: float, x_right: float, order: int, xi: float) -> float:
    """The coordinate x(xi) of a point of the element."""
    # (18) x(xi) = sum_a psi_a(xi) x_a, with the nodes equally spaced
    values = shape_values(order, xi)
    nodes = [x_left + (x_right - x_left) * a / order for a in range(order + 1)]
    x = 0.0
    for value, node in zip(values, nodes, strict=True):
        x += value * node
    return x


def element_stiffness(
    x_left: float,
    x_right: float,
    order: int,
    stiffness: Poly,
    rule: GaussRule,
) -> np.ndarray:
    """The element stiffness matrix k_e."""
    length = x_right - x_left
    size = order + 1
    matrix = np.zeros((size, size))
    for xi, weight in zip(rule.points, rule.weights, strict=True):
        ea = evaluate(stiffness, _coordinate(x_left, x_right, order, xi))
        slopes = shape_slopes(order, xi)
        for a in range(size):
            for b in range(a, size):
                # (21) k_ab = integral of EA psi_a' psi_b' (2/l_e) d xi
                matrix[a, b] += weight * ea * slopes[a] * slopes[b] * 2 / length
    # k_ba = k_ab: the lower triangle is a copy, so k_e is symmetric to the
    # last bit and so is K, whatever order the products were rounded in.
    for a in range(size):
        for b in range(a):
            matrix[a, b] = matrix[b, a]
    return matrix


def element_load(
    x_left: float,
    x_right: float,
    order: int,
    load: Poly,
    rule: GaussRule,
) -> np.ndarray:
    """The element load vector f_e."""
    length = x_right - x_left
    vector = np.zeros(order + 1)
    for xi, weight in zip(rule.points, rule.weights, strict=True):
        q = evaluate(load, _coordinate(x_left, x_right, order, xi))
        values = shape_values(order, xi)
        for a in range(order + 1):
            # (22) f_a = integral of q psi_a (l_e/2) d xi
            vector[a] += weight * q * values[a] * length / 2
    return vector
