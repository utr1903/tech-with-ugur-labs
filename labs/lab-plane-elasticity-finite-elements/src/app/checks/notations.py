"""Lecture: three notations, checked: index, tensor and matrix forms agree.

On every element of the patch, at every Gauss point, the stress and the
element stiffness per unit area come out the same in the three
notations, and sigma_V . eps_V equals sigma_ij eps_ij only because the
shear entry of eps_V carries the factor 2.
"""

from __future__ import annotations

import numpy as np

from app.checks.model import ROUNDING_LIMIT, CheckResult, record
from app.key import exact_for
from app.numeric.element import default_rule
from app.numeric.mapping import physical_gradients
from app.numeric.solve import Problem
from app.numeric.tensors import (
    b_matrix,
    elasticity_tensor,
    plane_stress_matrix,
    stiffness_index,
    stiffness_tensor,
    stiffness_voigt,
    strain_to_voigt,
    stress_index,
    stress_tensor,
    stress_to_voigt,
    stress_voigt,
)

LIMIT = f"{ROUNDING_LIMIT:.0e}"
# The product without the factor 2 must differ by more than this, relative.
DIFFERS = 1e-6


def _gap(a: np.ndarray, b: np.ndarray) -> float:
    """The largest |a - b| relative to the largest |b|."""
    return float(abs(a - b).max() / abs(b).max())


def _strain(grads: np.ndarray, d_e: list[float]) -> np.ndarray:
    """The strain tensor eps_ij of nodal values d_e, from eps_V = B d_e."""
    b = b_matrix(grads)
    v = [sum(b[r, c] * d_e[c] for c in range(len(d_e))) for r in range(3)]  # (43)
    return np.array([[v[0], v[2] / 2], [v[2] / 2, v[1]]])  # (33) gamma = 2 eps_12


def _contract(sig: np.ndarray, eps: np.ndarray) -> float:
    """sigma_ij eps_ij, summed over both indices."""
    return float(sum(sig[i, j] * eps[i, j] for i in range(2) for j in range(2)))


def _gaps(problem: Problem) -> tuple[float, float, float, float]:
    """Largest stress gap, k gap, energy gap with the factor 2, smallest without."""
    m = problem.material
    lam, mu = m.plane_stress_lambda, m.lame_mu
    d4, d = elasticity_tensor(lam, mu), plane_stress_matrix(m)
    exact = exact_for(problem)
    mesh = problem.mesh
    stress = stiff = energy = 0.0
    without = float("inf")
    for e, nodes in enumerate(mesh.elements):
        coords = mesh.nodes[list(nodes)]
        d_e = [
            (exact.u, exact.w)[i](mesh.nodes[a, 0], mesh.nodes[a, 1])
            for a in nodes
            for i in range(2)
        ]
        for xi in default_rule(mesh.element).points:
            grads, _ = physical_gradients(coords, mesh.element, xi, element_index=e)
            eps = _strain(grads, d_e)
            sig = stress_index(d4, eps)
            sig_v = stress_voigt(d, strain_to_voigt(eps))
            stress = max(
                stress,
                _gap(stress_to_voigt(sig), sig_v),
                _gap(stress_to_voigt(stress_tensor(lam, mu, eps)), sig_v),
            )
            k_v = stiffness_voigt(d, grads)
            stiff = max(
                stiff,
                _gap(stiffness_index(d4, grads), k_v),
                _gap(stiffness_tensor(lam, mu, grads), k_v),
            )
            full = _contract(sig, eps)
            eps_v = strain_to_voigt(eps)
            with_two = sum(sig_v[r] * eps_v[r] for r in range(3))  # (41)
            no_two = sig_v[0] * eps[0, 0] + sig_v[1] * eps[1, 1] + sig_v[2] * eps[0, 1]
            energy = max(energy, abs(with_two - full) / abs(full))
            without = min(without, abs(no_two - full) / abs(full))
    return stress, stiff, energy, without


def check_notations(problem: Problem) -> tuple[CheckResult, ...]:
    """Check 2 on the patch with one element: four lines."""
    stress, stiff, energy, without = _gaps(problem)
    element, gauss = problem.mesh.element, "every element and Gauss point"

    def line(computed: str, value: float, *, limit: str, passed: bool) -> CheckResult:
        """One notations record of this problem."""
        return record(
            "notations",
            problem.case,
            element,
            "fixed mesh",
            f"{computed}, {gauss}",
            value,
            limit=limit,
            passed=passed,
        )

    return (
        line(
            "largest stress gap, index and tensor against D eps_V, relative",
            stress,
            limit=LIMIT,
            passed=stress <= ROUNDING_LIMIT,
        ),
        line(
            "largest k gap per unit area, index and tensor against B^T D B, relative",
            stiff,
            limit=LIMIT,
            passed=stiff <= ROUNDING_LIMIT,
        ),
        line(
            "largest |sigma_V . eps_V - sigma_ij eps_ij| / |sigma_ij eps_ij|",
            energy,
            limit=LIMIT,
            passed=energy <= ROUNDING_LIMIT,
        ),
        line(
            "smallest |product without the factor 2 - sigma_ij eps_ij|, relative",
            without,
            limit="differs from sigma_ij eps_ij",
            passed=without > DIFFERS,
        ),
    )
