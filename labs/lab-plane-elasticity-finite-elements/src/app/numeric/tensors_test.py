"""Checks for the three notations."""

from __future__ import annotations

import numpy as np
import pytest

from app.numeric.tensors import (
    Material,
    elasticity_tensor,
    plane_strain_matrix,
    plane_stress_matrix,
    stiffness_index,
    stiffness_tensor,
    stiffness_voigt,
    strain_from_gradient,
    strain_to_voigt,
    stress_index,
    stress_tensor,
    stress_to_voigt,
    stress_voigt,
)
from app.reference import POISSON, YOUNGS_MODULUS

MATERIAL = Material(YOUNGS_MODULUS, POISSON)
GRADS = (
    np.array([[0.3, -1.2], [1.1, 0.4], [-0.7, 0.9]]),  # a T3
    np.array([[-9.0, -7.5], [8.1, -2.2], [10.3, 9.6], [-8.8, 11.4]]),  # a Q4
)
STRAINS = (
    np.array([[1e-3, 2e-4], [2e-4, -5e-4]]),
    np.array([[0.0, 3e-4], [3e-4, 0.0]]),
    np.array([[-2e-3, 1e-3], [1e-3, 7e-4]]),
)


def _cases() -> list[tuple[float, float, np.ndarray]]:
    """(lam, mu, D) for plane stress and plane strain."""
    mu = MATERIAL.lame_mu
    return [
        (MATERIAL.plane_stress_lambda, mu, plane_stress_matrix(MATERIAL)),
        (MATERIAL.lame_lambda, mu, plane_strain_matrix(MATERIAL)),
    ]


def test_three_notations_same_stress() -> None:
    # Property: index, tensor and Voigt stress agree to 1e-12 relative.
    for lam, mu, d in _cases():
        d4 = elasticity_tensor(lam, mu)
        for eps in STRAINS:
            by_index = stress_index(d4, eps)
            scale = np.abs(by_index).max()
            assert np.abs(stress_tensor(lam, mu, eps) - by_index).max() < 1e-12 * scale
            voigt = stress_voigt(d, strain_to_voigt(eps))
            assert np.abs(voigt - stress_to_voigt(by_index)).max() < 1e-12 * scale


def test_factor_two() -> None:
    # Property: sigma_V . eps_V = sigma_ij eps_ij; without the 2 on e12 they
    # differ by exactly sigma_12 eps_12.
    lam, mu, _ = _cases()[0]
    eps = STRAINS[0]
    sig = stress_tensor(lam, mu, eps)
    sig_v = stress_to_voigt(sig)
    full = float(np.einsum("ij,ij->", sig, eps))
    assert float(sig_v @ strain_to_voigt(eps)) == pytest.approx(full, rel=1e-12)
    naive = np.array([eps[0, 0], eps[1, 1], eps[0, 1]])
    gap = full - float(sig_v @ naive)
    assert gap == pytest.approx(sig[0, 1] * eps[0, 1], rel=1e-12)


@pytest.mark.parametrize("grads", GRADS, ids=["t3", "q4"])
def test_three_notations_same_stiffness(grads: np.ndarray) -> None:
    # Property: index, tensor and B^T D B stiffness agree to 1e-12 relative.
    for lam, mu, d in _cases():
        by_index = stiffness_index(elasticity_tensor(lam, mu), grads)
        scale = np.abs(by_index).max()
        assert np.abs(stiffness_tensor(lam, mu, grads) - by_index).max() < 1e-12 * scale
        assert np.abs(stiffness_voigt(d, grads) - by_index).max() < 1e-12 * scale


def test_tensor_symmetries() -> None:
    # Property: D_ijkl = D_jikl = D_klij.
    d4 = elasticity_tensor(1.7, 0.6)
    assert np.array_equal(d4, d4.transpose(1, 0, 2, 3))
    assert np.array_equal(d4, d4.transpose(2, 3, 0, 1))


def test_plane_stress_matrix_values() -> None:
    # Property: D = E/(1-nu^2) [[1, nu, 0], [nu, 1, 0], [0, 0, (1-nu)/2]].
    e, nu = 210e9, 0.3
    expected = (
        e / (1 - nu**2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    )
    got = plane_stress_matrix(Material(e, nu))
    assert np.abs(got - expected).max() < 1e-12 * expected.max()


def test_rigid_gradient_gives_zero_strain() -> None:
    # Property: a skew displacement gradient (rigid rotation) has zero strain.
    theta = 0.37
    grad = np.array([[0.0, -theta], [theta, 0.0]])
    assert np.array_equal(strain_from_gradient(grad), np.zeros((2, 2)))


def test_plane_strain_matrix_values() -> None:
    # Property: D has E(1-nu)/((1+nu)(1-2nu)) on the diagonal, E nu/((1+nu)(1-2nu))
    # off it and the shear modulus E/(2(1+nu)) in the last entry.
    e, nu = 210e9, 0.3
    denominator = (1 + nu) * (1 - 2 * nu)
    diagonal, off = e * (1 - nu) / denominator, e * nu / denominator
    expected = np.array(
        [[diagonal, off, 0.0], [off, diagonal, 0.0], [0.0, 0.0, e / (2 * (1 + nu))]]
    )
    got = plane_strain_matrix(Material(e, nu))
    assert np.abs(got - expected).max() < 1e-12 * expected.max()
