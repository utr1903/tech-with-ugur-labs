"""Lecture: why K is symmetric positive definite, and Cholesky, checked: the
hand-written solver against NumPy and against itself.

K must be symmetric and have no stiffness against a rigid shift, the
factorisation must succeed, and d, C and the residual must agree with
NumPy's solver and with K d = f.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from app.checks.measures import asymmetry, largest, null_sum
from app.checks.model import (
    ROUNDING_LIMIT,
    CheckResult,
    meshes_of,
    sci,
)
from app.checks.unsupported import unsupported_record
from app.numeric.cholesky import PIVOT_TOLERANCE
from app.numeric.crosscheck import numpy_cholesky, numpy_solve
from app.numeric.solve import FeSolution
from app.numeric.supports import free_block
from app.study.converge import Study


def _free(solution: FeSolution) -> tuple[np.ndarray, np.ndarray]:
    """K and f restricted to the free unknowns of `solution`."""
    return free_block(
        solution.stiffness_matrix, solution.load_vector, solution.partition
    )


def _pivot_ratio(solution: FeSolution) -> float:
    """The smallest C_jj^2 / K_jj of the free block; 1 with no unknowns."""
    k_free, _ = _free(solution)
    ratios = [
        float(solution.factor[j, j]) ** 2 / float(k_free[j, j])
        for j in range(k_free.shape[0])
    ]
    return min(ratios, default=1.0)


def _solve_gap(solution: FeSolution) -> float:
    """Largest |d - d_numpy| relative to the largest |d_numpy|."""
    k_free, f_free = _free(solution)
    reference = numpy_solve(k_free, f_free)
    free = np.array([solution.displacements[n] for n in solution.partition.free])
    return largest(free - reference) / (largest(reference) or 1.0)


def _factor_gap(solution: FeSolution) -> float:
    """Largest |C - C_numpy| relative to the largest |C_numpy|."""
    k_free, _ = _free(solution)
    reference = numpy_cholesky(k_free)
    return largest(solution.factor - reference) / (largest(reference) or 1.0)


def _residual(solution: FeSolution) -> float:
    """The largest |K d - f| of the free block relative to the largest |f|."""
    k_free, f_free = _free(solution)
    d = [float(solution.displacements[n]) for n in solution.partition.free]
    worst = 0.0
    for i in range(len(d)):
        row = -float(f_free[i])
        for j in range(len(d)):
            row += float(k_free[i, j]) * d[j]
        worst = max(worst, abs(row))
    return worst / (largest(f_free) or 1.0)


def _limit_text(limit: float, *, worst_is_small: bool) -> str:
    """The limit as printed: `> 1e-12` for a floor, `0` for an exact zero."""
    text = f"{limit:.0e}" if limit else "0"
    return f"> {text}" if worst_is_small else text


def _result(
    study: Study,
    computed: str,
    measure: Callable[[FeSolution], float],
    *,
    limit: float,
    worst_is_small: bool = False,
) -> CheckResult:
    """The largest (or, if `worst_is_small`, smallest) value over the meshes."""
    values = [measure(result.solution) for result in study.results]
    value = min(values) if worst_is_small else max(values)
    passed = value > limit if worst_is_small else value <= limit
    return CheckResult(
        check="solver",
        case=study.case.name,
        order=study.order,
        meshes=meshes_of(study),
        computed=computed,
        value=value,
        shown=sci(value),
        limit=_limit_text(limit, worst_is_small=worst_is_small),
        passed=passed,
    )


def check_solver(study: Study) -> tuple[CheckResult, ...]:
    """Check 1 on one study, plus the unsupported-K record for linear studies."""
    records = (
        _result(
            study,
            "largest |K_ij - K_ji|",
            lambda s: asymmetry(s.stiffness_matrix),
            limit=0.0,
        ),
        _result(
            study,
            "largest |K 1| / max|K| before supports",
            lambda s: null_sum(s.stiffness_matrix),
            limit=ROUNDING_LIMIT,
        ),
        _result(
            study,
            "smallest pivot / K_jj of the free block (C_jj^2 / K_jj)",
            _pivot_ratio,
            limit=PIVOT_TOLERANCE,
            worst_is_small=True,
        ),
        _result(
            study,
            "largest |d - d_numpy| / max|d_numpy|",
            _solve_gap,
            limit=ROUNDING_LIMIT,
        ),
        _result(
            study,
            "largest |C - C_numpy| / max|C_numpy|",
            _factor_gap,
            limit=ROUNDING_LIMIT,
        ),
        _result(
            study,
            "largest |K d - f| / max|f|",
            _residual,
            limit=ROUNDING_LIMIT,
        ),
    )
    if study.order == 1:
        return (*records, unsupported_record(study.case))
    return records
