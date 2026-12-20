"""Tests of the equilibrium derivation: force balance and moment balance."""

from __future__ import annotations

import sympy as sp

from app.derive.equilibrium import BETA, STRESS_FIELD, derive_equilibrium
from app.derive.symbols import B, X, Z


def test_force_balance_gives_the_divergence_of_stress() -> None:
    # Property: the element's force balance is sigma_ij,j + beta_i = 0, (35).
    result = derive_equilibrium().result
    for i in range(2):
        expected = (
            sp.diff(STRESS_FIELD[i][0], X) + sp.diff(STRESS_FIELD[i][1], Z) + BETA[i]
        )
        assert result["equilibrium"][i] == expected
    assert all(r == 0 for r in result["face_residuals"])


def test_moment_balance_gives_symmetry() -> None:
    # Property: the moment per area of a shrinking element is sigma_xz - sigma_zx.
    result = derive_equilibrium().result
    s_xz, s_zx = result["shear_values"]
    assert result["moment"] == s_xz - s_zx


def test_face_moments_sum_to_the_shear_difference_and_solve_to_symmetry() -> None:
    # Property: the four face moments of constant stress add to (s_xz - s_zx) b dx dz
    # and solving moment = 0 gives sigma_zx = sigma_xz.
    result = derive_equilibrium().result
    s_xz, s_zx = result["shear_values"]
    faces = result["face_moments"]
    assert len(faces) == 4
    dx, dz = result["element_size"]
    assert sp.expand(sum(faces) - (s_xz - s_zx) * B * dx * dz) == 0
    assert result["symmetry"] == sp.Eq(s_zx, s_xz)
