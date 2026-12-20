"""Fixtures for the check tests: the real studies and a way to corrupt them."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pytest

from app.numeric.solve import FeSolution
from app.study.converge import MeshResult, Study, studies

type StudyOf = Callable[[str, int], Study]
type Corrupt = Callable[[Study, Callable[[MeshResult], MeshResult]], Study]
type CorruptSolution = Callable[[Study, Callable[[FeSolution], FeSolution]], Study]


@pytest.fixture
def study_of() -> StudyOf:
    """Looks up the shared study of one case at one degree."""

    def find(name: str, order: int) -> Study:
        for study in studies():
            if study.case.name == name and study.order == order:
                return study
        raise AssertionError((name, order))

    return find


@pytest.fixture
def corrupt() -> Corrupt:
    """Returns a copy of a study whose every mesh result went through `change`."""

    def apply(study: Study, change: Callable[[MeshResult], MeshResult]) -> Study:
        return replace(study, results=tuple(change(r) for r in study.results))

    return apply


@pytest.fixture
def corrupt_solution() -> CorruptSolution:
    """Returns a copy of a study whose every solution went through `change`."""

    def apply(study: Study, change: Callable[[FeSolution], FeSolution]) -> Study:
        results = tuple(replace(r, solution=change(r.solution)) for r in study.results)
        return replace(study, results=results)

    return apply
