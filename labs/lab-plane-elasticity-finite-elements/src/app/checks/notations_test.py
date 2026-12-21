"""Tests for the notations check."""

from __future__ import annotations

import numpy as np
import pytest

from app.cases import build_problem
from app.checks import notations
from app.checks.notations import check_notations


def test_notations_agree_on_the_patch() -> None:
    # Property: stress, k_e and the energy product agree in three notations;
    # the product without the factor 2 differs.
    for element in ("q4", "t3"):
        results = check_notations(build_problem("patch", element, None))
        assert len(results) == 4
        assert all(r.passed for r in results)
        assert results[3].value > 1e-6


def test_notations_check_catches_missing_factor_two(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: a Voigt strain without the factor 2 on the shear fails the
    # stress line and the energy line with the factor.
    def halved(eps: np.ndarray) -> np.ndarray:
        return np.array([eps[0, 0], eps[1, 1], eps[0, 1]])

    monkeypatch.setattr(notations, "strain_to_voigt", halved)
    results = check_notations(build_problem("patch", "q4", None))
    assert [r.passed for r in results[:3]] == [False, True, False]
