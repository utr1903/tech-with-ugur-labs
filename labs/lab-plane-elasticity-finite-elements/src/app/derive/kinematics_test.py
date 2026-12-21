"""Tests of the strain and rigid-body derivations."""

from __future__ import annotations

import sympy as sp

from app.derive.kinematics import apply_operator, derive_rigid_body, derive_strain
from app.derive.symbols import DISPLACEMENT, TAU1, TAU2, THETA, U, W, X, Z


def test_strain_operator_applied_to_u_gives_the_voigt_strain() -> None:
    # Property: S u equals [u_,x, w_,z, u_,z + w_,x], the Voigt column of (33).
    result = derive_strain().result
    expected = sp.Matrix([sp.diff(U, X), sp.diff(W, Z), sp.diff(U, Z) + sp.diff(W, X)])
    assert result["voigt_operator"].shape == (3, 2)
    assert apply_operator(result["voigt_operator"], DISPLACEMENT) == expected
    assert sp.Matrix(result["voigt"]) == expected
    assert result["strain"][0, 1] == (sp.diff(U, Z) + sp.diff(W, X)) / 2


def test_rigid_body_general_solution() -> None:
    # Property: zero strain leaves exactly (tau1 - theta z, tau2 + theta x), (34).
    result = derive_rigid_body().result
    assert result["general"] == (TAU1 - THETA * Z, TAU2 + THETA * X)
    assert result["strain_of_general"] == sp.zeros(2, 2)


def test_second_derivatives_are_strain_derivatives() -> None:
    # Property: u_i,jk - (eps_ij,k + eps_ik,j - eps_jk,i) is 0 for all 8 (i, j, k).
    residuals = derive_rigid_body().result["identity_residuals"]
    assert len(residuals) == 8
    assert all(r == 0 for r in residuals)
