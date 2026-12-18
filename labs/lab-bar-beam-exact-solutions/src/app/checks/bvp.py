"""Lecture step 6, the solve_bvp check: compare with SciPy's boundary-value solver.

`solve_bvp` integrates the first-order system of the case numerically,
knowing nothing of the exact solution. Each field of the exact solution,
with the reference numbers put in, must agree with it to a relative
difference below 1e-6 on 201 points per span (the midspan force has
two spans, its halves).
"""

from __future__ import annotations

import numpy as np
import sympy as sp
from scipy.integrate import solve_bvp

from app.cases.model import Case
from app.checks.bvp_systems import System, Vec, build_system, numeric, span_grid
from app.checks.model import CheckLine
from app.errors import CheckError
from app.logging_setup import Logger
from app.reference.section import REFERENCE, numbers
from app.solve.model import Solution

LIMIT = 1e-6
_TOLERANCE = 1e-10  # solve_bvp's own, far below LIMIT
_MAX_NODES = 100_000
_START_NODES = 41
_POINTS = 201


def exact_states(
    system: System, solution: Solution, values: dict[sp.Symbol, float], s: Vec
) -> Vec:
    """The exact fields on every span at the points `s`, stacked as solve_bvp does."""
    rows = []
    for x0, x1 in system.spans:
        for name in system.fields:
            rows.append(numeric(solution.fields[name], values)(x0 + (x1 - x0) * s))
    stacked: Vec = np.vstack(rows)
    return stacked


def _relative(found: Vec, exact: Vec) -> float:
    """Largest difference over the largest exact value (absolute if that is 0)."""
    scale = float(np.max(np.abs(exact)))
    difference = float(np.max(np.abs(found - exact)))
    return difference / scale if scale > 0 else difference


def _lines(
    system: System, solution: Solution, values: dict[sp.Symbol, float], found: Vec
) -> tuple[CheckLine, ...]:
    """One line per field: its largest relative difference on every span."""
    s = span_grid(_POINTS)
    exact = exact_states(system, solution, values, s)
    n = len(system.fields)
    lines = []
    for index, name in enumerate(system.fields):
        # the same field on every span, stacked end to end
        rows = [k * n + index for k in range(len(system.spans))]
        difference = _relative(found[rows], exact[rows])
        lines.append(
            CheckLine(
                check="solve_bvp",
                detail=(
                    f"{name}, largest relative difference over {_POINTS} points "
                    "per span"
                ),
                value=f"{difference:.1e} (limit {LIMIT:.0e})",
                passed=difference < LIMIT,
                measure=difference,
            )
        )
    return tuple(lines)


def check_bvp(case: Case, solution: Solution, *, log: Logger) -> tuple[CheckLine, ...]:
    """One line per field: its largest relative difference from solve_bvp."""
    system = build_system(case, solution.theory, REFERENCE)
    values = numbers(case, REFERENCE)
    mesh: Vec = np.linspace(0.0, 1.0, _START_NODES)
    guess: Vec = np.zeros((len(system.fields) * len(system.spans), _START_NODES))
    try:
        log.info("Running solve_bvp...", case=case.name, theory=solution.theory)
        result = solve_bvp(
            system.fun, system.bc, mesh, guess, tol=_TOLERANCE, max_nodes=_MAX_NODES
        )
        lines = _lines(system, solution, values, result.sol(span_grid(_POINTS)))
    except Exception as err:
        log.exception(
            "Running solve_bvp failed.", case=case.name, theory=solution.theory
        )
        raise CheckError(f"solve_bvp could not run for {case.name}: {err}") from err
    else:
        if result.status != 0:
            log.error(
                "Running solve_bvp failed.",
                case=case.name,
                theory=solution.theory,
                status=int(result.status),
            )
            raise CheckError(
                f"solve_bvp did not converge for {case.name}: {result.message}"
            )
        log.info(
            "Running solve_bvp succeeded.",
            case=case.name,
            theory=solution.theory,
            nodes=int(result.x.size),
        )
        return lines
