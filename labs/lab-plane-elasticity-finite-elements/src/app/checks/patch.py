"""Lecture: the patch test, checked: a linear field is reproduced exactly.

With the exact linear displacement on its four corners, the distorted
patch must give the exact displacement at every node and the exact
(constant) stress at every Gauss point, to rounding, for T3 and Q4.
"""

from __future__ import annotations

from app.checks.model import ROUNDING_LIMIT, CheckResult, record
from app.key import exact_for
from app.numeric.element import default_rule
from app.numeric.recover import stress_at
from app.numeric.solve import FeSolution

LIMIT = f"{ROUNDING_LIMIT:.0e}"


def nodal_error(solution: FeSolution) -> float:
    """The largest nodal |d - d_exact| relative to the largest |d_exact|."""
    mesh = solution.problem.mesh
    exact = exact_for(solution.problem)
    worst = biggest = 0.0
    for a in range(mesh.nodes.shape[0]):
        x, z = mesh.nodes[a, 0], mesh.nodes[a, 1]
        for i, field in enumerate((exact.u, exact.w)):
            worst = max(worst, abs(solution.displacements[2 * a + i] - field(x, z)))
            biggest = max(biggest, abs(field(x, z)))
    return worst / biggest


def stress_error(solution: FeSolution) -> float:
    """The largest |sigma_h - sigma| at every Gauss point over the largest |sigma|."""
    mesh = solution.problem.mesh
    exact = exact_for(solution.problem)
    want = (exact.sigma_xx(0, 0), exact.sigma_zz(0, 0), exact.sigma_xz(0, 0))
    worst = 0.0
    for e in range(len(mesh.elements)):
        for xi in default_rule(mesh.element).points:
            found = stress_at(solution, e, xi)  # (54)
            worst = max(worst, *(abs(h - k) for h, k in zip(found, want, strict=True)))
    return worst / max(abs(s) for s in want)


def check_patch(solution: FeSolution) -> tuple[CheckResult, ...]:
    """Check 3 on one element of the patch: nodes, then stresses."""
    nodes, stresses = nodal_error(solution), stress_error(solution)
    element = solution.problem.mesh.element
    return tuple(
        record(
            "patch",
            "patch",
            element,
            "fixed mesh",
            computed,
            value,
            limit=LIMIT,
            passed=value <= ROUNDING_LIMIT,
        )
        for computed, value in (
            ("largest nodal |d - d_exact| / max|d_exact|", nodes),
            ("largest |sigma_h - sigma| at every Gauss point / max|sigma|", stresses),
        )
    )
