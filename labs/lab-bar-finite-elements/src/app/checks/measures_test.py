"""Tests for the plain measures."""

from __future__ import annotations

import numpy as np

from app.checks.measures import asymmetry, null_sum


def test_helpers_measure_what_they_say() -> None:
    # Property: the asymmetry and the null sum of known matrices are exact.
    k = np.array([[1.0, -1.0], [-1.0, 1.0]])
    assert asymmetry(k) == 0.0
    assert null_sum(k) == 0.0
    assert asymmetry(np.array([[1.0, 2.0], [0.5, 1.0]])) == 1.5
    assert null_sum(np.array([[1.0, 0.0], [0.0, 1.0]])) == 1.0
