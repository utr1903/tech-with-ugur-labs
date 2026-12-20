"""Lecture: error norms: the L2 and energy errors by the norm rule, relative.

Both norms integrate with a 4 x 4 rule (collapsed onto the triangle for T3),
which is exact for the lab's fields on rectangles and straight triangles.
The L2 error has the best-fit rigid motion of the error removed, and the
energy error needs no such step: a rigid motion carries no energy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.key import Exact, exact_for, shifted_exact
from app.numeric.energy import energy_product
from app.numeric.mapping import physical_gradients
from app.numeric.quadrature import AreaRule, square_rule
from app.numeric.recover import displacement_at, point_at, stress_at
from app.numeric.rigid import best_fit
from app.numeric.shape import check_element
from app.numeric.solve import FeSolution
from app.numeric.triangle_rules import collapsed_triangle_rule

NORM_POINTS = 4


@dataclass(frozen=True)
class Errors:
    """Relative L2 and energy errors, (56)."""

    l2: float
    energy: float


@dataclass(frozen=True)
class NormPoint:
    """One point of the norm rule: element, reference point, place, area weight."""

    element: int
    xi: tuple[float, float]
    point: tuple[float, float]
    weight: float  # rule weight times det J


def norm_rule(element: str) -> AreaRule:
    """The 4 x 4 rule on the square, or collapsed onto the triangle."""
    check_element(element)
    if element == "t3":
        return collapsed_triangle_rule(NORM_POINTS)
    return square_rule(NORM_POINTS)


def norm_points(solution: FeSolution) -> tuple[NormPoint, ...]:
    """Every point of the norm rule in every element, with its area weight."""
    mesh = solution.problem.mesh
    rule = norm_rule(mesh.element)
    points = []
    for e, nodes in enumerate(mesh.elements):
        coords = mesh.nodes[list(nodes)]
        for xi, w in zip(rule.points, rule.weights, strict=True):
            _, det = physical_gradients(coords, mesh.element, xi, element_index=e)
            points.append(NormPoint(e, xi, point_at(solution, e, xi), w * det))
    return tuple(points)


def _stress(exact: Exact, x: float, z: float) -> tuple[float, float, float]:
    """The exact (sigma_xx, sigma_zz, sigma_xz) at (x, z)."""
    return exact.sigma_xx(x, z), exact.sigma_zz(x, z), exact.sigma_xz(x, z)


def exact_energy(solution: FeSolution) -> float:
    """U = 1/2 a(u, u) = 1/2 integral of b sigma : epsilon, by the norm rule."""
    problem = solution.problem
    exact = exact_for(problem)
    total = 0.0
    for p in norm_points(solution):
        sigma = _stress(exact, *p.point)
        total += (
            p.weight
            * problem.thickness
            * energy_product(sigma, sigma, problem.material)
        )
    return 0.5 * total  # (58)


def _rigid_at(
    fit: tuple[float, float, float], point: tuple[float, float]
) -> tuple[float, float]:
    """The rigid displacement (tau1 - theta z, tau2 + theta x) of `fit`."""
    return fit[0] - fit[2] * point[1], fit[1] + fit[2] * point[0]  # (34)


def _l2_error(
    samples: list[tuple[tuple[float, float], tuple[float, float], float]],
    exact_norm_squared: float,
) -> float:
    """The L2 norm of the error minus its best-fit rigid motion, relative."""
    fit = best_fit(samples)
    total = 0.0
    for point, error, weight in samples:
        rigid = _rigid_at(fit, point)
        total += weight * ((error[0] - rigid[0]) ** 2 + (error[1] - rigid[1]) ** 2)
    return math.sqrt(total / exact_norm_squared)  # (56)


def relative_errors(solution: FeSolution) -> Errors:
    """The relative L2 error (best-fit rigid motion removed) and energy error."""
    problem = solution.problem
    exact = shifted_exact(solution)
    samples = []
    u_norm2 = a_error = a_exact = 0.0
    for p in norm_points(solution):
        x, z = p.point
        u_h = displacement_at(solution, p.element, p.xi)
        error = (exact.u(x, z) - u_h[0], exact.w(x, z) - u_h[1])
        samples.append((p.point, error, p.weight))
        u_norm2 += p.weight * (exact.u(x, z) ** 2 + exact.w(x, z) ** 2)
        sigma = _stress(exact, x, z)
        s_h = stress_at(solution, p.element, p.xi)
        diff = (sigma[0] - s_h[0], sigma[1] - s_h[1], sigma[2] - s_h[2])
        weight = p.weight * problem.thickness
        a_error += weight * energy_product(diff, diff, problem.material)
        a_exact += weight * energy_product(sigma, sigma, problem.material)
    return Errors(
        l2=_l2_error(samples, u_norm2), energy=math.sqrt(a_error / a_exact)
    )  # (56)
