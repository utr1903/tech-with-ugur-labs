"""The symbols every derivation uses, with the assumptions SymPy needs.

Used by every step of the lecture, so the notation of the README is
defined once. Positive stiffnesses and loads let SymPy simplify without
case splits; x is non-negative so singularity functions stay simple.
"""

from __future__ import annotations

from sympy import Function, Symbol, symbols

# x along the member from the left end, 0 <= x <= L
X = Symbol("x", nonnegative=True)

# Length and loads: L, point force P, distributed load q, its peak q_0
L = Symbol("L", positive=True)
P = Symbol("P", positive=True)
Q = Symbol("q", positive=True)
Q0 = Symbol("q_0", positive=True)

# Taper ratio: A(x) = A_0 (1 - alpha x / L), 0 < alpha < 1
ALPHA = Symbol("alpha", positive=True)

# Stiffnesses as single symbols: EA, EA_0 (tapered), EI, kappa G A
EA = Symbol("EA", positive=True)
EA0 = Symbol("EA_0", positive=True)
EI = Symbol("EI", positive=True)
KGA = Symbol("κGA", positive=True)

# Shear flexibility relative to bending, Omega = EI / (kappa G A L^2); it
# only appears in how a Timoshenko result is displayed
OMEGA = Symbol("Omega", positive=True)

# Young's modulus E and the depth coordinate z (down, from the axis)
E = Symbol("E", positive=True)
Z = Symbol("z")

# Integration constants C_1 .. C_4
CONSTANTS = symbols("C_1:5")

# Shear strain gamma of the Timoshenko beam, gamma = V / kappa G A
GAMMA = Symbol("gamma")

# Unknown fields: axial displacement u, deflection w, rotation phi
U = Function("u")(X)
W = Function("w")(X)
PHI = Function("phi")(X)

# Fields of the theory: normal force N, shear force V, bending moment M,
# normal strain epsilon and normal stress sigma
NF = Function("N")(X)
VF = Function("V")(X)
MF = Function("M")(X)
EPS = Function("epsilon")(X)
SIG = Function("sigma")(X)

# How a symbol prints in LaTeX where the default would be wrong.
LATEX_NAMES: dict[Symbol, str] = {
    KGA: r"\kappa GA",
    EA0: "EA_0",
}

# How a symbol is spelled as a parameter of the answer key.
KEY_NAMES: dict[Symbol, str] = {
    X: "x",
    L: "L",
    P: "P",
    Q: "q",
    Q0: "q0",
    ALPHA: "alpha",
    EA: "EA",
    EA0: "EA0",
    EI: "EI",
    KGA: "kGA",
}
