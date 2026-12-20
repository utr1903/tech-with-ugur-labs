"""Lecture: strain and stress in three notations, index, tensor and matrix.

The same linear elasticity written three ways: with indices
(`einsum`), with tensors (trace and identity) and in Voigt matrix form
(plain loops). The three must agree; the tests and the crosscheck
compare them. This module and `crosscheck.py` are the only ones that
may use NumPy's own tensor arithmetic.

Plane stress replaces lambda by lambda-bar in the index and tensor
forms; the caller picks, so every function takes `(lam, mu)`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Material:
    """An isotropic material given by Young's modulus and Poisson's ratio."""

    youngs_modulus: float
    poisson: float

    @property
    def lame_lambda(self) -> float:
        """lambda = E nu / ((1 + nu)(1 - 2 nu))."""
        e, nu = self.youngs_modulus, self.poisson
        return e * nu / ((1 + nu) * (1 - 2 * nu))  # (38)

    @property
    def lame_mu(self) -> float:
        """mu = E / (2 (1 + nu))."""
        return self.youngs_modulus / (2 * (1 + self.poisson))  # (38)

    @property
    def plane_stress_lambda(self) -> float:
        """lambda-bar = 2 lambda mu / (lambda + 2 mu), the plane-stress lambda."""
        lam, mu = self.lame_lambda, self.lame_mu
        return 2 * lam * mu / (lam + 2 * mu)  # (39)


def elasticity_tensor(lam: float, mu: float) -> np.ndarray:
    """The fourth-order tensor D_ijkl, built entry by entry."""
    d4 = np.zeros((2, 2, 2, 2))
    for i in range(2):
        for j in range(2):
            for k in range(2):
                for el in range(2):
                    d4[i, j, k, el] = lam * (i == j) * (k == el) + mu * (
                        (i == k) * (j == el) + (i == el) * (j == k)
                    )  # (37) lam d_ij d_kl + mu (d_ik d_jl + d_il d_jk)
    return d4


def plane_stress_matrix(m: Material) -> np.ndarray:
    """The 3 x 3 matrix D of plane stress, with lambda-bar in place of lambda."""
    lam, mu = m.plane_stress_lambda, m.lame_mu
    return np.array(
        [[lam + 2 * mu, lam, 0.0], [lam, lam + 2 * mu, 0.0], [0.0, 0.0, mu]]
    )  # (39)


def plane_strain_matrix(m: Material) -> np.ndarray:
    """The 3 x 3 matrix D of plane strain, with the ordinary lambda."""
    lam, mu = m.lame_lambda, m.lame_mu
    return np.array(
        [[lam + 2 * mu, lam, 0.0], [lam, lam + 2 * mu, 0.0], [0.0, 0.0, mu]]
    )  # (40)


def strain_from_gradient(grad: np.ndarray) -> np.ndarray:
    """The small strain from the displacement gradient, grad[i, j] = u_{i,j}."""
    return np.asarray(0.5 * (grad + grad.T))  # (33) eps_ij = (u_i,j + u_j,i) / 2


def strain_to_voigt(eps: np.ndarray) -> np.ndarray:
    """[e11, e22, 2 e12]: the shear entry is the engineering shear strain."""
    return np.array([eps[0, 0], eps[1, 1], 2 * eps[0, 1]])  # (33) eps_V


def stress_to_voigt(sig: np.ndarray) -> np.ndarray:
    """[s11, s22, s12]: the shear entry is the stress itself, no factor two."""
    return np.array([sig[0, 0], sig[1, 1], sig[0, 1]])  # (41) sigma_V


def stress_index(d4: np.ndarray, eps: np.ndarray) -> np.ndarray:
    """Index notation: sigma_ij = D_ijkl eps_kl."""
    return np.asarray(np.einsum("ijkl,kl->ij", d4, eps))  # (37)


def stress_tensor(lam: float, mu: float, eps: np.ndarray) -> np.ndarray:
    """Tensor notation: sigma = lam tr(eps) 1 + 2 mu eps."""
    return np.asarray(lam * np.trace(eps) * np.eye(2) + 2 * mu * eps)  # (37)


def stress_voigt(d: np.ndarray, eps_v: np.ndarray) -> np.ndarray:
    """Matrix notation: sigma_V = D eps_V, in loops."""
    sig_v = np.zeros(3)
    for i in range(3):
        for j in range(3):
            sig_v[i] += d[i, j] * eps_v[j]  # (41)
    return sig_v


def as_dof_matrix(k4: np.ndarray) -> np.ndarray:
    """Reshapes k[a, i, b, k] to the dof matrix [2a + i, 2b + k]."""
    n = k4.shape[0]
    return np.asarray(k4.reshape(2 * n, 2 * n))


def stiffness_index(d4: np.ndarray, grads: np.ndarray) -> np.ndarray:
    """Index notation: k_aibk = psi_a,j D_ijkl psi_b,l; grads[a, j] = psi_a,j."""
    k4 = np.einsum("aj,ijkl,bl->aibk", grads, d4, grads)  # (44)
    return as_dof_matrix(k4)


def stiffness_tensor(lam: float, mu: float, grads: np.ndarray) -> np.ndarray:
    """Tensor notation: k_aibk = lam g_a,i g_b,k + mu (d_ik g_a.g_b + g_b,i g_a,k)."""
    dots = np.einsum("aj,bj->ab", grads, grads)
    k4 = (
        lam * np.einsum("ai,bk->aibk", grads, grads)
        + mu * np.einsum("ik,ab->aibk", np.eye(2), dots)
        + mu * np.einsum("bi,ak->aibk", grads, grads)
    )  # (44) with (37) put in
    return as_dof_matrix(k4)


def b_matrix(grads: np.ndarray) -> np.ndarray:
    """The 3 x 2 n_a matrix B with eps_V = B d_e; grads[a, j] = psi_a,j."""
    n = grads.shape[0]
    b = np.zeros((3, 2 * n))
    for a in range(n):
        b[0, 2 * a] = grads[a, 0]  # (43) eps_11
        b[1, 2 * a + 1] = grads[a, 1]  # (43) eps_22
        b[2, 2 * a] = grads[a, 1]  # (43) 2 eps_12
        b[2, 2 * a + 1] = grads[a, 0]  # (43) 2 eps_12
    return b


def stiffness_voigt(d: np.ndarray, grads: np.ndarray) -> np.ndarray:
    """Matrix notation: B^T D B per unit area, in loops."""
    b = b_matrix(grads)
    size = b.shape[1]
    k = np.zeros((size, size))
    for p in range(size):
        for q in range(size):
            for r in range(3):
                for s in range(3):
                    k[p, q] += b[r, p] * d[r, s] * b[s, q]  # (44) B^T D B
    return k
