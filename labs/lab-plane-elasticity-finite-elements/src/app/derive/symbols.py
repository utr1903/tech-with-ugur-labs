"""The symbols every derivation uses, with the assumptions SymPy needs.

Used by every step of the lecture, so the notation of the README is
defined once. The plane is part 1's x-z plane with z pointing down;
x_1 = x, x_2 = z, u_1 = u, u_2 = w. Moduli, lengths and loads are
positive so SymPy can simplify without case splits.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import ELEMENT_LATEX_NAMES

# Coordinates x_1 = x (along the beam) and x_2 = z (down)
X = sp.Symbol("x", real=True)
Z = sp.Symbol("z", real=True)
COORDS = (X, Z)
# Reference coordinates of an element
XI1 = sp.Symbol("ξ_1", real=True)
XI2 = sp.Symbol("ξ_2", real=True)

# Material: Young's modulus, Poisson's ratio, Lame constants, lambda-bar
E = sp.Symbol("E", positive=True)
NU = sp.Symbol("ν", positive=True)
LAM = sp.Symbol("λ", positive=True)
MU = sp.Symbol("μ", positive=True)
LAM_BAR = sp.Symbol("λ̄", positive=True)

# Section and beam: width b, height h, length L, second moment I
B = sp.Symbol("b", positive=True)
H = sp.Symbol("h", positive=True)
L = sp.Symbol("L", positive=True)
# printed I; spelled out here because a bare `I` reads as `l` or `1`
SECOND_MOMENT = sp.Symbol("I", positive=True)
# Loads: end shear P, end moment M; curvature chi; aspect ratio r
P = sp.Symbol("P", positive=True)
M = sp.Symbol("M", positive=True)
CHI = sp.Symbol("χ", real=True)
R = sp.Symbol("r", positive=True)

# Rigid-body motion: rotation theta, translations tau_1, tau_2
THETA = sp.Symbol("θ", real=True)
TAU1 = sp.Symbol("τ_1", real=True)
TAU2 = sp.Symbol("τ_2", real=True)

# Strain and stress components as plain numbers (no field behind them)
EPS_XX = sp.Symbol("ε_xx", real=True)
EPS_YY = sp.Symbol("ε_yy", real=True)
EPS_ZZ = sp.Symbol("ε_zz", real=True)
EPS_XZ = sp.Symbol("ε_xz", real=True)
GAMMA_XZ = sp.Symbol("γ_xz", real=True)
SIG_XX = sp.Symbol("σ_xx", real=True)
SIG_ZZ = sp.Symbol("σ_zz", real=True)
SIG_XZ = sp.Symbol("σ_xz", real=True)

# The displacement field u_i(x, z) and the test field v_i(x, z)
U = sp.Function("u")(X, Z)
W = sp.Function("w")(X, Z)
DISPLACEMENT = (U, W)
TEST = (sp.Function("v_x")(X, Z), sp.Function("v_z")(X, Z))

# Whole tensors, named in a step's left-hand side
GRAD_U = sp.Symbol("∇u")
STRAIN = sp.Symbol("ε")
STRESS = sp.Symbol("σ")
# printed without `_` or `^`, which SymPy's text printer would rearrange
DOUBLE_SUM = sp.Symbol("σᵢⱼεᵢⱼ")
VOIGT_PRODUCT = sp.Symbol("σᵥᵀεᵥ")
VOIGT_NO_TWO = sp.Symbol("σᵥᵀε′ᵥ")

# The strains and the tensor in the summed bilinear form, and the stress
# product of the weak form, indices printed as unicode subscripts
EPS_IJ_V = sp.Symbol("εᵢⱼ(v)")
EPS_KL_U = sp.Symbol("εₖₗ(u)")
D_IJKL = sp.Symbol("Dᵢⱼₖₗ")
SIGMA_EPS_V = sp.Symbol("σᵢⱼεᵢⱼ(v)")
EDGE_WORK = sp.Symbol("∮ b vᵢσᵢⱼmⱼ ds")
# The five terms of F(v): the body force and the four edges of the rectangle,
# named in brackets so the text printer does not turn the words into
# subscript letters; F_SUM is their sum written in the lecture's order
F_BODY = sp.Symbol("F[β]")
EDGE_NAMES = ("tip", "root", "bottom", "top")
F_EDGES = tuple(sp.Symbol(f"F[{edge}]") for edge in EDGE_NAMES)
F_SUM = sp.Symbol("F[β] + F[root] + F[tip] + F[top] + F[bottom]")

# The moment of the small element's faces about its centre, +x, -x, +z, -z
FACES = ("+x", "-x", "+z", "-z")
# in brackets, so the text printer shows every face the same way
FACE_NAMES = tuple(sp.Symbol(f"moment[{face}]") for face in FACES)
MOMENT = sp.Symbol("moment")

# How a symbol prints in LaTeX where the default would be wrong.
LATEX_NAMES: dict[sp.Symbol, str] = {
    LAM_BAR: r"\bar\lambda",
    EPS_XX: r"\varepsilon_{xx}",
    EPS_YY: r"\varepsilon_{yy}",
    EPS_ZZ: r"\varepsilon_{zz}",
    EPS_XZ: r"\varepsilon_{xz}",
    GRAD_U: r"\nabla\mathbf{u}",
    STRAIN: r"\boldsymbol{\varepsilon}",
    STRESS: r"\boldsymbol{\sigma}",
    DOUBLE_SUM: r"\sigma_{ij}\varepsilon_{ij}",
    VOIGT_PRODUCT: r"\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V",
    VOIGT_NO_TWO: r"\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}'_V",
    EPS_IJ_V: r"\varepsilon_{ij}(\mathbf{v})",
    EPS_KL_U: r"\varepsilon_{kl}(\mathbf{u})",
    D_IJKL: "D_{ijkl}",
    SIGMA_EPS_V: r"\sigma_{ij}\varepsilon_{ij}(\mathbf{v})",
    EDGE_WORK: r"\oint b v_i\sigma_{ij}m_j \mathrm{d}s",
    F_BODY: r"F_{\beta}",
    **{f: rf"F_{{\text{{{e}}}}}" for f, e in zip(F_EDGES, EDGE_NAMES, strict=True)},
    F_SUM: (
        r"F_{\beta} + F_{\text{root}} + F_{\text{tip}} + F_{\text{top}}"
        r" + F_{\text{bottom}}"
    ),
    sp.Symbol("∂/∂x"): r"\frac{\partial}{\partial x}",
    sp.Symbol("∂/∂z"): r"\frac{\partial}{\partial z}",
    MOMENT: r"\text{moment}",
    sp.Symbol("difference"): r"\text{difference}",
    sp.Symbol("differences"): r"\text{differences}",
    **{
        name: rf"\text{{moment}}_{{{face}}}"
        for name, face in zip(FACE_NAMES, FACES, strict=True)
    },
    **ELEMENT_LATEX_NAMES,
}


def axis(index: int) -> str:
    """The letter of axis `index`: 0 is x, 1 is z (2 is y, out of the plane)."""
    return "xzy"[index]
