"""Tests of the elasticity law, plane stress, plane strain and the factor 2."""

from __future__ import annotations

import sympy as sp

from app.derive.plane import derive_plane_strain, derive_plane_stress
from app.derive.symbols import EPS_XZ, EPS_ZZ, LAM, LAM_BAR, MU, NU, SIG_XZ, E
from app.derive.tensors import derive_elasticity, derive_voigt_energy


def test_lame_constants_from_uniaxial_tension() -> None:
    # Property: E and nu of a tension test give lambda and mu of (38).
    lame = derive_elasticity().result["lame"]
    assert sp.simplify(lame[LAM] - E * NU / ((1 + NU) * (1 - 2 * NU))) == 0
    assert sp.simplify(lame[MU] - E / (2 * (1 + NU))) == 0


def test_isotropic_tensor_has_minor_and_major_symmetry() -> None:
    # Property: D_ijkl = D_jikl = D_ijlk = D_klij for every index, and the
    # index form equals lambda tr(eps) 1 + 2 mu eps.
    result = derive_elasticity().result
    assert result["symmetry_residuals"]
    assert all(r == 0 for r in result["symmetry_residuals"])
    assert result["tensor_form_residual"] == sp.zeros(2, 2)


def test_plane_stress_matrix_uses_lambda_bar() -> None:
    # Property: D of (39) is the isotropic matrix with lambda-bar, and
    # lambda-bar = 2 lambda mu / (lambda + 2 mu) turns the 3D stress into it.
    result = derive_plane_stress().result
    # independent of the code: lambda-bar as typed here, and in E and nu
    assert sp.simplify(result["lambda_bar"] - 2 * LAM * MU / (LAM + 2 * MU)) == 0
    lame = derive_elasticity().result["lame"]
    assert sp.simplify(result["lambda_bar"].subs(lame) - E * NU / (1 - NU**2)) == 0
    # read off the eliminated stress, not typed: d sigma_xx / d eps_zz
    assert result["lambda_bar"] == sp.factor(
        sp.diff(result["sigma_xx_in_plane"], EPS_ZZ)
    )
    assert result["D"] == sp.Matrix(
        [[LAM_BAR + 2 * MU, LAM_BAR, 0], [LAM_BAR, LAM_BAR + 2 * MU, 0], [0, 0, MU]]
    )
    factor = E / (1 - NU**2)
    expected = factor * sp.Matrix([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]])
    assert sp.simplify(result["D_in_E_nu"] - expected) == sp.zeros(3, 3)
    assert result["residual"] == sp.zeros(2, 2)


def test_plane_strain_matrix_uses_lambda() -> None:
    # Property: D of (40) is the isotropic matrix with lambda, and sigma_yy != 0.
    result = derive_plane_strain().result
    assert result["D"] == sp.Matrix(
        [[LAM + 2 * MU, LAM, 0], [LAM, LAM + 2 * MU, 0], [0, 0, MU]]
    )
    assert result["sigma_out_of_plane"] != 0


def test_voigt_energy_difference() -> None:
    # Property: with gamma = 2 eps_xz sigma_V^T eps_V = sigma_ij eps_ij exactly;
    # without the 2 it misses sigma_xz eps_xz.
    result = derive_voigt_energy().result
    assert result["difference"] == 0
    assert result["difference_without_two"] == SIG_XZ * EPS_XZ
