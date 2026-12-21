"""Tests for the link to part 1."""

from __future__ import annotations

import pytest

from app.checks.link import check_link


def test_link_holds_for_part_1_beam() -> None:
    # Property: EB matches, shear coefficients 0 and 1.5, Timoshenko's 1.2.
    results = check_link()
    assert all(r.passed for r in results)
    assert [r.value for r in results[1:]] == pytest.approx([0.0, 1.5, 1.2], abs=1e-9)


def test_link_check_catches_wrong_root() -> None:
    # Property: the second root constant set to 0 fails the 1.5 line.
    results = check_link(roots=(0.0, 0.0))
    assert [r.passed for r in results] == [True, True, False, True]
