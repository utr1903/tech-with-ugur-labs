"""Shared setup for the check tests: all sixteen solutions, solved once."""

from __future__ import annotations

import pytest

from app.cases.catalogue import all_solutions
from app.cases.model import Case
from app.logging_setup import get_logger
from app.solve.model import Solution


@pytest.fixture(scope="module")
def solved() -> tuple[tuple[Case, Solution], ...]:
    """Solves every case in every theory once per test module."""
    return all_solutions(log=get_logger())


def named(
    solved: tuple[tuple[Case, Solution], ...], case: str, theory: str
) -> tuple[Case, Solution]:
    """Picks one solved pair by case name and theory."""
    return next((c, s) for c, s in solved if c.name == case and s.theory == theory)
