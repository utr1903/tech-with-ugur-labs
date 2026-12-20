"""Lecture: strain energy, checked: U_h from below, rising, exact for the patch.

A displacement method loaded by tractions underestimates the strain
energy: U_h <= U on every mesh, and U_h rises as nested meshes are
refined. The patch reproduces its field, so there U_h = U.
"""

from __future__ import annotations

from app.checks.model import ROUNDING_LIMIT, CheckResult, mesh_name, record
from app.checks.rates import meshes_of
from app.numeric.energy import strain_energy
from app.numeric.norms import exact_energy
from app.numeric.solve import FeSolution
from app.study.rates import Study

LIMIT = f"{ROUNDING_LIMIT:.0e}"
# Over several meshes the largest value is printed; on one mesh, its own.
BOUND = "(U_h - U) / U"


def _of_study(study: Study) -> tuple[CheckResult, ...]:
    """The bound over every mesh and the smallest rise between nested meshes."""
    meshes = meshes_of(study)
    above = max(r.strain_energy / r.exact_energy - 1 for r in study.results)  # (58)
    rises = [
        (fine.strain_energy - coarse.strain_energy) / fine.exact_energy
        for coarse, fine in zip(study.results, study.results[1:], strict=False)
    ]
    rise = min(rises)
    return (
        record(
            "energy",
            study.case,
            study.element,
            meshes,
            f"largest {BOUND}",
            above,
            limit=f"<= {LIMIT}",
            passed=above <= ROUNDING_LIMIT,
        ),
        record(
            "energy",
            study.case,
            study.element,
            meshes,
            "smallest rise of U_h / U from one mesh to the next",
            rise,
            limit="> 0",
            passed=rise > 0,
        ),
    )


def _of_solution(solution: FeSolution) -> CheckResult:
    """The patch: |U_h - U| / U; a cantilever: the bound on its one mesh."""
    problem = solution.problem
    u_h, u = strain_energy(solution), exact_energy(solution)  # (58)
    patch = problem.case == "patch"
    value = abs(u_h - u) / u if patch else u_h / u - 1
    return record(
        "energy",
        problem.case,
        problem.mesh.element,
        mesh_name(solution),
        "|U_h - U| / U" if patch else BOUND,
        value,
        limit=LIMIT if patch else f"<= {LIMIT}",
        passed=value <= ROUNDING_LIMIT,
    )


def check_energy(subject: Study | FeSolution) -> tuple[CheckResult, ...]:
    """Check 5 on a study (bound and rise) or on one solve (patch or bound)."""
    if isinstance(subject, Study):
        return _of_study(subject)
    return (_of_solution(subject),)
