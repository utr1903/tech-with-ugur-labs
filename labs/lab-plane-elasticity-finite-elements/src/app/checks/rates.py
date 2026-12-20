"""Lecture: convergence rates, checked: measured slopes against the theory.

On the end-shear cantilever the L2 error must fall like l_max^2 and the
energy error like l_max (57): the slope of the last pair within 0.2 of
the theory, and closer to it at every refinement.
"""

from __future__ import annotations

from app.checks.model import SLOPE_TOLERANCE, CheckResult, record
from app.study.rates import Study, slopes

# (name, index in the slope pair, theory)
NORMS = (("L2", 0, 2), ("energy", 1, 1))


def meshes_of(study: Study) -> str:
    """The meshes of a study: `2x2…16x16`."""
    first, last = study.results[0].mesh, study.results[-1].mesh
    return f"{first[0]}x{first[1]}…{last[0]}x{last[1]}"


def check_rates(study: Study) -> tuple[CheckResult, ...]:
    """Check 4 on one element's study: one line per norm, stating both conditions."""
    found = slopes(study)
    coarse, fine = study.results[-2].mesh, study.results[-1].mesh
    results = []
    for name, index, theory in NORMS:
        distances = [abs(pair[index] - theory) for pair in found]
        falls = all(b < a for a, b in zip(distances, distances[1:], strict=False))
        last = found[-1][index]
        shown = ", ".join(f"{d:.3f}" for d in distances)
        results.append(
            record(
                "rates",
                study.case,
                study.element,
                meshes_of(study),
                (
                    f"slope of the {name} error, {coarse[0]}x{coarse[1]} to "
                    f"{fine[0]}x{fine[1]}; distance to {theory} "
                    f"{'falls' if falls else 'does not fall'} at every "
                    f"refinement ({shown})"
                ),
                last,
                limit=f"theory {theory}, ±{SLOPE_TOLERANCE}, distance falling",
                passed=abs(last - theory) <= SLOPE_TOLERANCE and falls,
                shown=f"{last:.3f}",
            )
        )
    return tuple(results)
