"""Lecture: Cholesky, checked: K, its null space and the hand-written solve.

K must be symmetric, give no force for a rigid motion, be refused by
Cholesky before supports (its null space is exactly the three rigid
modes) and, after supports, give the d NumPy gives, with a residual at
rounding.
"""

from __future__ import annotations

import numpy as np

from app.checks.model import ROUNDING_LIMIT, CheckResult, record
from app.errors import NotPositiveDefiniteError
from app.numeric.cholesky import factor
from app.numeric.crosscheck import null_count, numpy_solve
from app.numeric.rigid import rigid_vectors
from app.numeric.solve import FeSolution
from app.numeric.supports import free_block, partition

LIMIT = f"{ROUNDING_LIMIT:.0e}"
RIGID_MODES = 3


def largest(values: np.ndarray) -> float:
    """The largest absolute entry; 0 for an empty array."""
    return float(abs(values).max()) if values.size else 0.0


def mesh_name(solution: FeSolution) -> str:
    """`4x4` for a cantilever grid; `fixed` for the patch."""
    mesh = solution.problem.mesh
    if not mesh.sides:
        return "fixed mesh"
    return f"{len(mesh.sides['top'])}x{len(mesh.sides['root'])}"


def _asymmetry(k: np.ndarray) -> float:
    """The largest |K_ij - K_ji|."""
    return largest(k - k.T)


def _rigid_force(solution: FeSolution) -> float:
    """The largest |K r| / max|K| over tau1, tau2, theta, each scaled to max 1."""
    k = solution.stiffness_matrix
    worst = 0.0
    for r in rigid_vectors(solution.problem.mesh):
        unit = r / largest(r)
        force = np.zeros(k.shape[0])
        for i in range(k.shape[0]):
            for j in range(k.shape[1]):
                force[i] += k[i, j] * unit[j]
        worst = max(worst, largest(force))
    return worst / largest(k)


def _refused_column(k: np.ndarray) -> int:
    """The column whose pivot Cholesky refuses; 0 if it factors K."""
    try:
        factor(k)
    except NotPositiveDefiniteError as err:
        return err.column
    return 0


def _free_system(solution: FeSolution) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """K_ff, f_f - K_fp d_p and the solved d_f."""
    problem = solution.problem
    part = partition(len(solution.displacements), problem.prescribed)
    k_free, rhs = free_block(
        solution.stiffness_matrix, solution.load_vector, part, problem.prescribed
    )
    d_free = np.array([solution.displacements[dof] for dof in part.free])
    return k_free, rhs, d_free


def _solve_gap(solution: FeSolution) -> float:
    """The largest |d_f - d_numpy| / max|d_numpy|."""
    k_free, rhs, d_free = _free_system(solution)
    reference = numpy_solve(k_free, rhs)
    return largest(d_free - reference) / largest(reference)


def _residual(solution: FeSolution) -> float:
    """The largest |K_ff d_f - (f_f - K_fp d_p)| / max|f_f - K_fp d_p|."""
    k_free, rhs, d_free = _free_system(solution)
    worst = 0.0
    for i in range(len(d_free)):
        row = -rhs[i]
        for j in range(len(d_free)):
            row += k_free[i, j] * d_free[j]  # (53)
        worst = max(worst, abs(row))
    return worst / largest(rhs)


def check_solver(solution: FeSolution) -> tuple[CheckResult, ...]:
    """Check 1 on one solve: six lines."""
    problem = solution.problem
    k = solution.stiffness_matrix

    def line(
        computed: str,
        value: float,
        *,
        limit: str,
        passed: bool,
        shown: str | None = None,
    ) -> CheckResult:
        """One solver record of this solve."""
        return record(
            "solver",
            problem.case,
            problem.mesh.element,
            mesh_name(solution),
            computed,
            value,
            limit=limit,
            passed=passed,
            shown=shown,
        )

    asym, rigid = _asymmetry(k), _rigid_force(solution)
    column, nulls = _refused_column(k), null_count(k, ROUNDING_LIMIT)
    gap, residual = _solve_gap(solution), _residual(solution)
    return (
        line("largest |K_ij - K_ji|", asym, limit="0", passed=asym == 0.0),
        line(
            "largest |K r| / max|K|, r = tau1, tau2, theta scaled to largest entry 1",
            rigid,
            limit=LIMIT,
            passed=rigid <= ROUNDING_LIMIT,
        ),
        line(
            "Cholesky of K before supports refused; first pivot not positive",
            float(column),
            limit="refused",
            passed=column > 0,
            shown=f"column {column}",
        ),
        line(
            f"eigenvalues of K below {LIMIT} of the largest (the rigid modes)",
            float(nulls),
            limit=str(RIGID_MODES),
            passed=nulls == RIGID_MODES,
            shown=str(nulls),
        ),
        line(
            "K_ff factorised; largest |d_f - d_numpy| / max|d_numpy|",
            gap,
            limit=LIMIT,
            passed=gap <= ROUNDING_LIMIT,
        ),
        line(
            "largest |K_ff d_f - (f_f - K_fp d_p)| / max|f_f - K_fp d_p|",
            residual,
            limit=LIMIT,
            passed=residual <= ROUNDING_LIMIT,
        ),
    )
