"""Fixtures for the check tests: each case solved once on its default mesh."""

from __future__ import annotations

from collections.abc import Callable
from functools import cache

import pytest

from app.cases import build_problem
from app.logging_setup import get_logger
from app.numeric.solve import FeSolution, solve_problem

type SolutionOf = Callable[[str, str], FeSolution]


@cache
def _solved(case: str, element: str) -> FeSolution:
    """`case` on `element` at its default mesh, solved once per test run."""
    return solve_problem(build_problem(case, element, None), log=get_logger())


@pytest.fixture
def solution_of() -> SolutionOf:
    """Looks up the shared solution of one case on one element."""
    return _solved
