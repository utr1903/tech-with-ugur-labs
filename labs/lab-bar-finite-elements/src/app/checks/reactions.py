"""Lecture: supports and reactions, checked: the support reactions against the key's end
forces.

R0 must equal N(0) and RL must equal -N(L), part 1's convention.
"""

from __future__ import annotations

import math

from app.checks.model import ROUNDING_LIMIT, CheckResult, meshes_of, sci
from app.key import exact_n
from app.study.converge import Study


def check_reactions(study: Study) -> tuple[CheckResult, ...]:
    """Check 6: every reaction the case has, against the key, on every mesh."""
    case = study.case
    n = exact_n(case)
    expected = {"R0": ("N(0)", n(0.0))}
    if case.fixed_right:
        expected["RL"] = ("-N(L)", -n(case.length))
    records = []
    for name, (source, key) in expected.items():
        worst = max(
            abs(result.solution.reactions.get(name, math.inf) - key) / abs(key)
            for result in study.results
        )
        records.append(
            CheckResult(
                check="reactions",
                case=case.name,
                order=study.order,
                meshes=meshes_of(study),
                computed=f"largest |{name} - key| / |key| with key {source}",
                value=worst,
                shown=sci(worst),
                limit=f"{ROUNDING_LIMIT:.0e}",
                passed=worst <= ROUNDING_LIMIT,
            )
        )
    return tuple(records)
