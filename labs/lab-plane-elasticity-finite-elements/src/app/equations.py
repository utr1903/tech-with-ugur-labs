"""The lab's numbered equations, once, as short plain text.

Used by every step of the lecture that prints or quotes an equation,
so the number a step shows is the number the README uses. Parts 1 and 2
own (1) to (32), quoted and never renumbered; this lab's start at (33).
"""

from __future__ import annotations

from collections.abc import Mapping

EQUATIONS: Mapping[int, str] = {
    33: "strain: eps_ij = (u_i,j + u_j,i) / 2; eps_V = S u",
    34: "rigid-body motion: u_1 = tau_1 - theta x_2, u_2 = tau_2 + theta x_1",
    35: "equilibrium: sigma_ij,j + beta_i = 0, sigma_ij = sigma_ji",
    36: "traction: t_i = sigma_ij m_j",
    37: "Hooke's law: sigma_ij = D_ijkl eps_kl, "
    "D_ijkl = lambda d_ij d_kl + mu (d_ik d_jl + d_il d_jk)",
    38: "Lame constants: lambda = E nu / ((1 + nu)(1 - 2 nu)), mu = E / (2 (1 + nu))",
    39: "plane stress D, with lambda_bar = 2 lambda mu / (lambda + 2 mu)",
    40: "plane strain D",
    41: "Voigt form: sigma_V = D eps_V, sigma_V^T eps_V = sigma_ij eps_ij",
    42: "weak form: a(u, v) = integral of eps_ij(v) D_ijkl eps_kl(u) b dA; "
    "F(v) = integral of v_i beta_i b dA + integral of v_i t_i b ds",
    43: "u_i^h = sum of psi_a d_ai; eps_V = B d_e",
    44: "element stiffness: k_e = integral of B^T D B b dA; "
    "k_aibk = integral of psi_a,j D_ijkl psi_b,l b dA",
    45: "T3 shape functions: 1 - xi_1 - xi_2, xi_1, xi_2",
    46: "T3 element stiffness: k_e = B^T D B b A_e",
    47: "Q4 shape functions: (1 + xi_1^a xi_1)(1 + xi_2^a xi_2) / 4",
    48: "mapping: x_i = sum of psi_a x_i^a; J_ij = dx_i / dxi_j",
    49: "psi_a,i = dpsi_a/dxi_j (J^-1)_ji; dA = det J dxi_1 dxi_2",
    50: "2D Gauss rule: integral of g dA ~ sum of omega_c g(xi_c) det J(xi_c)",
    51: "edge load: f_e = integral of Psi^T t b ds, ds = (l / 2) dxi",
    52: "body load: f_e = integral of Psi^T beta b dA",
    53: "prescribed values: K_ff d_f = f_f - K_fp d_p",
    54: "recovered stress: sigma_V = D B d_e",
    55: "locking ratio: zeta = (1 - nu^2) / (1 + (1 - nu) r^2 / 2)",
    56: "error norms: L2 with the best-fit rigid motion removed; energy sqrt(a(e, e))",
    57: "rates: energy error <= c l_max, L2 error <= c l_max^2",
    58: "energies: U_h = d^T K d / 2 and U = a(u, u) / 2",
    59: "tip deflection: w(L, 0) = P L^3 / (3 E I) + c L",
}
