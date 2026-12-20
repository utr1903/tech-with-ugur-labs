"""Lecture: the best approximation and the energy bound: U_h from the solution and U
from the exact one.

The finite element energy never exceeds the exact one; the tests and the
checks hold the two against each other.
"""

from __future__ import annotations

from app.cases import BarCase
from app.key import exact_u
from app.numeric.composite import composite
from app.numeric.poly import evaluate
from app.numeric.solve import FeSolution

EXACT_ENERGY_PARTS = 64


def strain_energy(solution: FeSolution) -> float:
    """The energy U_h of the finite element solution, from K and d."""
    k, d = solution.stiffness_matrix, solution.displacements
    total = 0.0
    for i in range(len(d)):
        row = 0.0
        for j in range(len(d)):
            row += k[i, j] * d[j]
        # (29) U_h = 1/2 d^T K d
        total += d[i] * row
    return total / 2


def exact_energy(case: BarCase) -> float:
    """The exact energy U = 1/2 (integral of q u + P u(L)) of `case`."""
    u = exact_u(case)

    def work(x: float) -> float:
        return evaluate(case.load, x) * u(x)

    # (29) U = 1/2 F(u), with F from (15)
    return (
        composite(0.0, case.length, EXACT_ENERGY_PARTS, work)
        + case.end_force * u(case.length)
    ) / 2
