"""Lecture: element stiffness and element load vectors by Gauss quadrature."""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from app.numeric.mapping import check_orientation, physical_gradients
from app.numeric.quadrature import AreaRule, GaussRule, square_rule
from app.numeric.shape import check_element, shape_values
from app.numeric.tensors import stiffness_voigt
from app.numeric.triangle_rules import TRIANGLE_RULES


def default_rule(element: str) -> AreaRule:
    """The rule that is exact for the stiffness of an undistorted element."""
    check_element(element)
    return TRIANGLE_RULES[1] if element == "t3" else square_rule(2)


def element_stiffness(
    coords: np.ndarray,
    element: str,
    d: np.ndarray,
    thickness: float,
    rule: AreaRule,
    *,
    element_index: int = 0,
) -> np.ndarray:
    """k_e = sum_g w_g b det J B^T D B, in the dof order (x_a, z_a)."""
    check_orientation(coords, element, element_index=element_index)
    size = 2 * coords.shape[0]
    k = np.zeros((size, size))
    for xi, w in zip(rule.points, rule.weights, strict=True):
        grads, det = physical_gradients(
            coords, element, xi, element_index=element_index
        )
        k_unit = stiffness_voigt(d, grads)
        for p in range(size):
            for q in range(size):
                k[p, q] += w * thickness * det * k_unit[p, q]  # (44)
    return k


def edge_load(
    start: tuple[float, float],
    end: tuple[float, float],
    traction: Callable[[float, float], tuple[float, float]],
    thickness: float,
    rule: GaussRule,
) -> np.ndarray:
    """Nodal forces [fx_s, fz_s, fx_e, fz_e] of a traction on a straight edge."""
    dx, dz = end[0] - start[0], end[1] - start[1]
    half_length = 0.5 * math.hypot(dx, dz)
    f = np.zeros(4)
    for xi, w in zip(rule.points, rule.weights, strict=True):
        s = (1 + xi) / 2
        tx, tz = traction(start[0] + s * dx, start[1] + s * dz)
        for node, psi in enumerate((1 - s, s)):
            f[2 * node] += w * half_length * thickness * psi * tx  # (51)
            f[2 * node + 1] += w * half_length * thickness * psi * tz  # (51)
    return f


def body_load(
    coords: np.ndarray,
    element: str,
    beta: tuple[float, float],
    thickness: float,
    rule: AreaRule,
    *,
    element_index: int = 0,
) -> np.ndarray:
    """Nodal forces f_(a,i) = sum_g w_g b psi_a beta_i det J of a body force."""
    check_orientation(coords, element, element_index=element_index)
    f = np.zeros(2 * coords.shape[0])
    for xi, w in zip(rule.points, rule.weights, strict=True):
        _, det = physical_gradients(coords, element, xi, element_index=element_index)
        for a, psi in enumerate(shape_values(element, xi)):
            for i in range(2):
                f[2 * a + i] += w * thickness * psi * beta[i] * det  # (52)
    return f
