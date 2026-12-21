"""Lecture: strain energy: U_h = 1/2 d^T K d and the energy product of two stresses."""

from __future__ import annotations

from app.numeric.solve import FeSolution
from app.numeric.tensors import Material


def strain_energy(solution: FeSolution) -> float:
    """U_h = 1/2 d^T K d, written as two loops over the dofs of K."""
    k = solution.stiffness_matrix
    d = solution.displacements
    total = 0.0
    for p in range(len(d)):
        row = 0.0
        for q in range(len(d)):
            row += k[p, q] * d[q]
        total += d[p] * row
    return 0.5 * total  # (58)


def energy_product(
    sigma_a: tuple[float, float, float],
    sigma_b: tuple[float, float, float],
    material: Material,
) -> float:
    """sigma_a : epsilon(sigma_b) of a plane stress state, per unit area.

    The strains follow from the stresses by Hooke's law inverted:
    eps_xx = (s_xx - nu s_zz)/E, eps_zz = (s_zz - nu s_xx)/E, gamma = s_xz/G.
    """
    e, nu = material.youngs_modulus, material.poisson
    eps_xx = (sigma_b[0] - nu * sigma_b[1]) / e
    eps_zz = (sigma_b[1] - nu * sigma_b[0]) / e
    gamma = sigma_b[2] / material.lame_mu
    return sigma_a[0] * eps_xx + sigma_a[1] * eps_zz + sigma_a[2] * gamma  # (58)
