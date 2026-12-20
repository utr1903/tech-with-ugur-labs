"""Steps 9 to 13 checked together: every check on every study.

The full run holds each study to all six checks over its mesh ladder;
`checks_at` is the tour's view of one mesh.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from app.checks.energy import check_energy
from app.checks.key_errors import check_key
from app.checks.model import CheckResult
from app.checks.nodes import check_nodes
from app.checks.rates import check_rates
from app.checks.reactions import check_reactions
from app.checks.solver import check_solver
from app.errors import CheckError
from app.numeric.energy import exact_energy
from app.study.converge import Study


def check_study(study: Study) -> tuple[CheckResult, ...]:
    """All six checks of one study, in the order of the lecture."""
    return (
        *check_solver(study),
        *check_key(study),
        *check_rates(study),
        *check_nodes(study),
        *check_energy(study, exact_energy(study.case)),
        *check_reactions(study),
    )


def run_checks(studies: Sequence[Study]) -> tuple[CheckResult, ...]:
    """Every check on every study."""
    return tuple(result for study in studies for result in check_study(study))


def checks_at(study: Study, elements: int) -> tuple[CheckResult, ...]:
    """The checks of one study that hold mesh by mesh, taken on one mesh.

    The answer key and the rates compare meshes with each other, so their
    lines are those of the whole ladder.
    """
    chosen = tuple(r for r in study.results if r.elements == elements)
    if not chosen:
        raise CheckError(f"the study has no mesh of {elements} elements")
    single = replace(study, results=chosen)
    return (
        *check_solver(single),
        *check_key(study),
        *check_rates(study),
        *check_nodes(single),
        *check_energy(single, exact_energy(study.case)),
        *check_reactions(single),
    )
