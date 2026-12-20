"""The symbols every derivation uses, with the assumptions SymPy needs.

Used by every step of the lecture, so the notation of the README is
defined once. Positive stiffnesses and loads let SymPy simplify without
case splits; x is non-negative as in part 1.
"""

from __future__ import annotations

import sympy as sp

# x along the bar from the left end, 0 <= x <= L
X = sp.Symbol("x", nonnegative=True)
# the reference coordinate of an element, -1 <= xi <= 1
XI = sp.Symbol("ξ", real=True)
# element length l_e and the left node x_1 of the element
ELL = sp.Symbol("ℓ_e", positive=True)
X1 = sp.Symbol("x_1", nonnegative=True)

# Length and loads: L, point force P, distributed load q, its peak q_0
L = sp.Symbol("L", positive=True)
P = sp.Symbol("P", positive=True)
Q = sp.Symbol("q", positive=True)
Q0 = sp.Symbol("q_0", positive=True)

# Taper ratio: A(x) = A_0 (1 - alpha x / L), 0 < alpha < 1
ALPHA = sp.Symbol("alpha", positive=True)

# Axial stiffness EA as one symbol, and EA_0 for the tapered bar
EA = sp.Symbol("EA", positive=True)
EA0 = sp.Symbol("EA_0", positive=True)

# How a symbol prints in LaTeX where the default would be wrong.
LATEX_NAMES: dict[sp.Symbol, str] = {
    XI: r"\xi",
    ELL: r"\ell_e",
    ALPHA: r"\alpha",
    EA0: "EA_0",
}


def psi(index: int) -> sp.Function:
    """The shape function psi_index as a SymPy function of xi."""
    return sp.Function(f"ψ_{index}")


def gauss_point(index: int) -> sp.Symbol:
    """The Gauss point xi_index."""
    return sp.Symbol(f"ξ_{index}", real=True)


def gauss_weight(index: int) -> sp.Symbol:
    """The Gauss weight omega_index."""
    return sp.Symbol(f"ω_{index}", real=True)
