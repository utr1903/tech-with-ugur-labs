"""Checks for the lab's named failures."""

from __future__ import annotations

from app.errors import LabError, NotPositiveDefiniteError


def test_the_pivot_error_names_its_column() -> None:
    # Property: the message names the 1-based column and the error keeps it.
    err = NotPositiveDefiniteError(3)
    assert isinstance(err, LabError)
    assert err.column == 3
    assert "column 3" in str(err)
