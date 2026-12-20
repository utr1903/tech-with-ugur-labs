"""The lab's numbered equations, once, as short plain text.

Used by every step of the lecture that prints or quotes an equation,
so the number a step shows is the number the README uses. Part 1's
equations (1) to (13) are quoted, never renumbered; this lab's start
at (14).
"""

from __future__ import annotations

from collections.abc import Mapping

EQUATIONS: Mapping[int, str] = {
    14: "weak form: a(u, v) = F(v) for all v in U",
    15: "a(u, v) = integral of EA u' v' dx; F(v) = integral of q v dx + P v(L)",
    16: "potential energy: Pi(v) = a(v, v) / 2 - F(v)",
    17: "u_h = sum of psi_j d_j; K_ij = a(psi_j, psi_i); f_i = F(psi_i)",
    18: "mapping: x(xi) = sum of psi_a(xi) x_a; dx/dxi = l_e / 2",
    19: "linear shape functions: (1 - xi) / 2 and (1 + xi) / 2",
    20: "quadratic shape functions: xi (xi - 1) / 2, 1 - xi^2, xi (xi + 1) / 2",
    21: "element stiffness: k_e,ab = integral of EA psi_a' psi_b' (2 / l_e) dxi",
    22: "element load: f_e,a = integral of q psi_a (l_e / 2) dxi",
    23: "Gauss rule: integral of g dxi over -1..1 ~ sum of omega_k g(xi_k)",
    24: "assembly: K = sum of Z_e^T k_e Z_e, and the same for f",
    25: "reactions: r = K_r d - f_r (force on the node along +x)",
    26: "Cholesky factor: C_jj and C_ij from the entries of K",
    27: "solve: C y = f forward, then C^T d = y backward",
    28: "Galerkin orthogonality: a(u - u_h, v_h) = 0",
    29: "energies: U_h = d^T K d / 2 and U = F(u) / 2",
    30: "rates: energy-norm error <= c l^p, L2 error <= c l^(p+1)",
    31: "nodal exactness: u(x_i) - u_h(x_i) = a(u - u_h, Gamma_i) = 0",
    32: "recovered force: N_h = EA u_h'",
}
