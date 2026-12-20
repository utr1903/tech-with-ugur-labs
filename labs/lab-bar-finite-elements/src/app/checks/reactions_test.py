"""Tests for the reactions check."""

from __future__ import annotations

from dataclasses import replace

from app.checks.conftest import CorruptSolution, StudyOf
from app.checks.reactions import check_reactions
from app.numeric.solve import FeSolution


def test_reactions_check_passes_on_the_real_study(study_of: StudyOf) -> None:
    # Property: the ramp's two reactions and the taper's one match the key.
    ramp = check_reactions(study_of("bar-fixed-fixed-ramp", 1))
    assert [r.computed for r in ramp] == [
        "largest |R0 - key| / |key| with key N(0)",
        "largest |RL - key| / |key| with key -N(L)",
    ]
    assert all(r.passed for r in ramp)
    taper = check_reactions(study_of("bar-taper-tip-force", 2))
    assert len(taper) == 1
    assert taper[0].passed


def test_reactions_check_catches_swapped_reactions(
    study_of: StudyOf, corrupt_solution: CorruptSolution
) -> None:
    # Property: R0 and RL exchanged (q0 L / 6 against q0 L / 3) fail both lines.
    def swap(solution: FeSolution) -> FeSolution:
        found = solution.reactions
        return replace(solution, reactions={"R0": found["RL"], "RL": found["R0"]})

    study = corrupt_solution(study_of("bar-fixed-fixed-ramp", 2), swap)
    assert [r.passed for r in check_reactions(study)] == [False, False]


def test_reactions_check_catches_a_missing_reaction(
    study_of: StudyOf, corrupt_solution: CorruptSolution
) -> None:
    # Property: a solution without RL fails the RL line instead of skipping it.
    def drop(solution: FeSolution) -> FeSolution:
        return replace(solution, reactions={"R0": solution.reactions["R0"]})

    study = corrupt_solution(study_of("bar-fixed-fixed-ramp", 1), drop)
    assert [r.passed for r in check_reactions(study)] == [True, False]
