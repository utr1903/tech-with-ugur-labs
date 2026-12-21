"""Lecture: shear locking: the pure-bending tip deflection against its prediction."""

from __future__ import annotations

from dataclasses import dataclass

from app import reference as ref
from app.cases import build_problem
from app.logging_setup import Logger
from app.numeric.mesh import node_at
from app.numeric.solve import FeSolution, solve_problem

CASE = "cantilever-end-moment"
LOCKING_ELEMENTS = (1, 2, 5, 10, 20, 40, 80)

# Rows already measured in this process (logger objects cannot be cache keys).
_MEASURED: dict[int, LockingRow] = {}


@dataclass(frozen=True)
class LockingRow:
    """One row of the locking table."""

    elements: int
    ratio: float  # r = element length over depth
    q4: float
    t3: float
    predicted: float


def predicted_ratio(r: float, poisson: float = ref.POISSON) -> float:
    """zeta = (1 - nu^2) / (1 + (1 - nu) r^2 / 2)."""
    return (1 - poisson**2) / (1 + 0.5 * (1 - poisson) * r**2)  # (55)


def tip_deflection(solution: FeSolution) -> float:
    """Mean tip w minus mean root w, over the nodes at the top and the bottom."""
    mesh = solution.problem.mesh
    length = float(mesh.nodes[:, 0].max())
    half = ref.HEIGHT / 2

    def mean_w(x: float) -> float:
        top, bottom = node_at(mesh, x, -half), node_at(mesh, x, half)
        d = solution.displacements
        return float(0.5 * (d[2 * top + 1] + d[2 * bottom + 1]))

    return mean_w(length) - mean_w(0.0)


def _zeta(element: str, elements: int, log: Logger) -> float:
    """The tip deflection of a one-row cantilever over the exact -chi L^2 / 2."""
    problem = build_problem(CASE, element, (elements, 1))
    solution = solve_problem(problem, log=log)
    length = float(problem.mesh.nodes[:, 0].max())
    chi = ref.END_MOMENT / (ref.YOUNGS_MODULUS * ref.SECOND_MOMENT)
    return tip_deflection(solution) / (-chi * length**2 / 2)


def locking_row(elements: int, *, log: Logger) -> LockingRow:
    """Both elements on one row of `elements` cells, with the prediction."""
    try:
        log.info("Measuring the locking ratio...", elements=elements)
        ratio = (ref.MOMENT_LENGTH / elements) / ref.HEIGHT
        row = LockingRow(
            elements=elements,
            ratio=ratio,
            q4=_zeta("q4", elements, log),
            t3=_zeta("t3", elements, log),
            predicted=predicted_ratio(ratio),
        )
    except Exception:
        log.exception("Measuring the locking ratio failed.", elements=elements)
        raise
    else:
        log.info("Measuring the locking ratio succeeded.", q4=row.q4)
        return row


def locking_table(*, log: Logger) -> tuple[LockingRow, ...]:
    """The rows for every element count of the lab, measured once per process."""
    for n in LOCKING_ELEMENTS:
        if n not in _MEASURED:
            _MEASURED[n] = locking_row(n, log=log)
    return tuple(_MEASURED[n] for n in LOCKING_ELEMENTS)
