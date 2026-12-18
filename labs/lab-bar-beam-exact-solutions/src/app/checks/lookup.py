"""Test helper: pick one solved pair out of the sixteen."""

from __future__ import annotations

from app.cases.model import Case
from app.solve.model import Solution


def named(
    solved: tuple[tuple[Case, Solution], ...], case: str, theory: str
) -> tuple[Case, Solution]:
    """Picks one solved pair by case name and theory."""
    return next((c, s) for c, s in solved if c.name == case and s.theory == theory)
