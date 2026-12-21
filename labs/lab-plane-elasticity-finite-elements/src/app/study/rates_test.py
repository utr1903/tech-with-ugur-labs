"""Tests for the convergence studies."""

from __future__ import annotations

import pytest

from app.logging_setup import Logger
from app.study.rates import largest_diameter, run_study, slopes

SMALL = ((2, 2), (4, 4), (8, 8))


def test_slopes_rise_toward_theory_on_small_meshes(log: Logger) -> None:
    # Property: Q4 end-shear 2x2, 4x4, 8x8: energy slopes 0.918, 0.976 (+-0.01);
    # L2 slopes 1.812, 1.940 (+-0.01).
    study = run_study("cantilever-end-shear", "q4", SMALL, log=log)
    found = slopes(study)
    assert [s[1] for s in found] == pytest.approx([0.918, 0.976], abs=0.01)
    assert [s[0] for s in found] == pytest.approx([1.812, 1.940], abs=0.01)
    assert [r.unknowns for r in study.results] == [
        2 * 3 * 3 - 3,
        2 * 5 * 5 - 3,
        2 * 9 * 9 - 3,
    ]


def test_largest_diameter_halves_with_doubling() -> None:
    # Property: the cell diagonal of an nx x nz grid is hypot(L/nx, h/nz).
    assert largest_diameter("cantilever-end-shear", (2, 2)) == pytest.approx(
        0.1 * 2**0.5 / 2
    )
    assert largest_diameter("cantilever-end-shear", (4, 4)) == pytest.approx(
        largest_diameter("cantilever-end-shear", (2, 2)) / 2
    )
