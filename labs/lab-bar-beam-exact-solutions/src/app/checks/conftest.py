"""Helpers the check tests share.

The sixteen solved pairs come from the `solved` fixture of the suite-wide
`conftest.py`; this picks one of them by name.
"""

from __future__ import annotations

from app.cases.model import Case
from app.solve.model import Solution


def named(
    solved: tuple[tuple[Case, Solution], ...], case: str, theory: str
) -> tuple[Case, Solution]:
    """Picks one solved pair by case name and theory."""
    return next((c, s) for c, s in solved if c.name == case and s.theory == theory)
