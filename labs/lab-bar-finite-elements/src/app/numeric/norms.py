"""Step 12, measuring the error: the L2 and energy norms and the samples.

Every number is relative: the norm of the error divided by the same norm
of the exact solution, so a value of 1.0 means the answer is no better
than u_h = 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.key import exact_n, exact_u
from app.numeric.composite import PARTS_PER_ELEMENT, composite
from app.numeric.poly import evaluate
from app.numeric.recover import displacement_at, force_at
from app.numeric.solve import FeSolution

SAMPLES_PER_ELEMENT = 11


@dataclass(frozen=True)
class Errors:
    """Relative errors of one solution against the exact one."""

    l2: float  # sqrt(int (u - u_h)^2) / sqrt(int u^2)
    energy: float  # sqrt(int EA (u' - u_h')^2) / sqrt(int EA u'^2)
    nodal: float  # max |u - u_h| at the nodes / max |u| over the samples
    u_max: float  # max |u - u_h| over the samples / max |u|
    n_max: float  # max |N - N_h| over the samples / max |N|


def _xi_of(x: float, left: float, right: float) -> float:
    """Reference coordinate of `x` in the element [left, right]."""
    return 2 * (x - left) / (right - left) - 1


def relative_errors(solution: FeSolution) -> Errors:
    """All five relative errors of `solution` against the key."""
    case, mesh, d = solution.case, solution.mesh, solution.displacements
    u, n = exact_u(case), exact_n(case)
    l2_error = l2_exact = energy_error = energy_exact = 0.0
    u_peak = n_peak = u_error = n_error = 0.0
    for e, nodes in enumerate(mesh.elements):
        left, right = float(mesh.nodes[nodes[0]]), float(mesh.nodes[nodes[-1]])

        def gap_u(
            x: float, e: int = e, left: float = left, right: float = right
        ) -> float:
            return u(x) - displacement_at(mesh, d, e, _xi_of(x, left, right))

        def gap_n(
            x: float, e: int = e, left: float = left, right: float = right
        ) -> float:
            xi = _xi_of(x, left, right)
            return n(x) - force_at(mesh, d, e, xi, case.stiffness)

        def stiffness(x: float) -> float:
            return evaluate(case.stiffness, x)

        parts = PARTS_PER_ELEMENT
        l2_error += composite(left, right, parts, lambda x: gap_u(x) ** 2)
        l2_exact += composite(left, right, parts, lambda x: u(x) ** 2)
        # ||v||_a^2 = int EA v'^2 = int N^2 / EA, with N = EA u' (32)
        energy_error += composite(
            left, right, parts, lambda x: gap_n(x) ** 2 / stiffness(x)
        )
        energy_exact += composite(
            left, right, parts, lambda x: n(x) ** 2 / stiffness(x)
        )
        for s in range(SAMPLES_PER_ELEMENT):
            x = left + (right - left) * s / (SAMPLES_PER_ELEMENT - 1)
            u_peak = max(u_peak, abs(u(x)))
            n_peak = max(n_peak, abs(n(x)))
            u_error = max(u_error, abs(gap_u(x)))
            n_error = max(n_error, abs(gap_n(x)))
    nodal = 0.0
    for node, x in enumerate(mesh.nodes):
        nodal = max(nodal, abs(u(float(x)) - float(d[node])))
    return Errors(
        l2=math.sqrt(l2_error / l2_exact),
        energy=math.sqrt(energy_error / energy_exact),
        nodal=nodal / u_peak,
        u_max=u_error / u_peak,
        n_max=n_error / n_peak,
    )
