"""Step 10 checked: the support reactions against the key's end forces.

R0 must equal N(0) and RL must equal -N(L), part 1's convention.
"""

from __future__ import annotations

from app.checks.model import REACTION_LIMIT, CheckResult, meshes_of, sci
from app.key import exact_n
from app.study.converge import Study


def check_reactions(study: Study) -> tuple[CheckResult, ...]:
    """Check 6: every reaction against the key, relative, on every mesh."""
    case = study.case
    n = exact_n(case)
    keys = {"R0": n(0.0), "RL": -n(case.length)}
    records = []
    for name in study.results[0].solution.reactions:
        key = keys[name]
        worst = max(
            abs(result.solution.reactions[name] - key) / abs(key)
            for result in study.results
        )
        source = "N(0)" if name == "R0" else "-N(L)"
        records.append(
            CheckResult(
                check="reactions",
                case=case.name,
                order=study.order,
                meshes=meshes_of(study),
                computed=f"largest |{name} - ({source})| / |{source}|, from the key",
                value=worst,
                shown=sci(worst),
                limit=f"{REACTION_LIMIT:.0e}",
                passed=worst <= REACTION_LIMIT,
            )
        )
    return tuple(records)
