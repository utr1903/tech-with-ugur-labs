"""Lecture: the best approximation and the energy bound, checked: the finite element
energy stays below the exact one.

U_h never exceeds U, and refining a mesh by halving never lowers U_h.
"""

from __future__ import annotations

from app.checks.model import ROUNDING_LIMIT, CheckResult, meshes_of, sci
from app.study.converge import Study


def check_energy(study: Study, exact: float) -> tuple[CheckResult, ...]:
    """Check 5: U_h below U on every mesh, and rising from mesh to mesh."""
    energies = [result.strain_energy for result in study.results]
    above = max((found - exact) / exact for found in energies)
    records = [
        CheckResult(
            check="energy",
            case=study.case.name,
            order=study.order,
            meshes=meshes_of(study),
            computed="largest (U_h - U) / U",
            value=above,
            shown=sci(above),
            limit=f"{ROUNDING_LIMIT:.0e}",
            passed=above <= ROUNDING_LIMIT,
        )
    ]
    if len(energies) > 1:
        steps = [
            (fine - coarse) / exact
            for coarse, fine in zip(energies, energies[1:], strict=False)
        ]
        lowest = min(steps)
        records.append(
            CheckResult(
                check="energy",
                case=study.case.name,
                order=study.order,
                meshes=meshes_of(study),
                computed=(
                    "smallest change of U_h when the element count doubles, over U"
                ),
                value=lowest,
                shown=sci(lowest),
                limit=f"> -{ROUNDING_LIMIT:.0e}",
                passed=lowest >= -ROUNDING_LIMIT,
            )
        )
    return tuple(records)
