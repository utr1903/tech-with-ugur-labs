"""The symbols of the element half of the lecture: nodes, sides, rules, loads.

Used by the derivations from the shape functions on. A node's number is
an upper index, so it never reads as a coordinate index: node a sits at
(x^a, z^a) and carries the values (u^a, w^a); the corner of the square
is (xi_1^a, xi_2^a). Gauss points carry an upper index in brackets,
xi^(k) on the line and xi^(c) on an area. The names print with unicode
superscripts as text and as the LaTeX in `ELEMENT_LATEX_NAMES`.
"""

from __future__ import annotations

import sympy as sp

SUPERSCRIPT = {1: "¹", 2: "²", 3: "³", 4: "⁴"}
NODES = (1, 2, 3, 4)

# Reference coordinates (the same symbols as in `symbols.py`) and part 2's xi
REFERENCE = (sp.Symbol("ξ_1", real=True), sp.Symbol("ξ_2", real=True))
XI = sp.Symbol("ξ", real=True)

# Element sides, an edge length, the element area, the locking ratio
ELL_X = sp.Symbol("ℓ_x", positive=True)
ELL_Z = sp.Symbol("ℓ_z", positive=True)
ELL = sp.Symbol("ℓ", positive=True)
AREA_E = sp.Symbol("A_e", positive=True)
ZETA = sp.Symbol("ζ", positive=True)
# Shear modulus, section area and the constant of the root condition
G = sp.Symbol("G", positive=True)
AREA = sp.Symbol("A", positive=True)
ROOT = sp.Symbol("c", real=True)
# A body force constant over an element
BETA_X = sp.Symbol("β_x", real=True)
BETA_Z = sp.Symbol("β_z", real=True)
BETA = (BETA_X, BETA_Z)
# The corner (xi_1^a, xi_2^a) of node a of the square
CORNER = (sp.Symbol("ξ₁ᵃ", real=True), sp.Symbol("ξ₂ᵃ", real=True))
# The two line rules of a product rule: point k of the first, k' of the
# second, each with an upper index in brackets as every Gauss point
K, K_PRIME = sp.Symbol("k", integer=True), sp.Symbol("k'", integer=True)
LINE_POINT = sp.Symbol("ξ⁽ᵏ⁾", real=True)
LINE_WEIGHT = sp.Symbol("ω⁽ᵏ⁾", real=True)
LINE_POINT_PRIME = sp.Symbol("ξ⁽ᵏ'⁾", real=True)
LINE_WEIGHT_PRIME = sp.Symbol("ω⁽ᵏ'⁾", real=True)
# Names a step's left-hand side uses; superscript h marks the element's
DET_J = sp.Symbol("det J")
JACOBIAN = sp.Symbol("J")
U_H = sp.Symbol("uʰ")
W_H = sp.Symbol("wʰ")
STRAIN_H = sp.Symbol("εʰ_V")
ENERGY_H = sp.Symbol("Uʰ")
CHI_H = sp.Symbol("χʰ")
STIFFNESS_H = sp.Symbol("(EI)ʰ")
NODAL_FORCES = sp.Symbol("kₑdₑ")


def _node(letter: str, a: int, **assumptions: bool) -> sp.Symbol:
    """The symbol `letter` with node a as a superscript, e.g. x^2."""
    return sp.Symbol(f"{letter}{SUPERSCRIPT[a]}", **assumptions)


def node_x(a: int) -> sp.Symbol:
    """The x coordinate x^a of node a."""
    return _node("x", a, real=True)


def node_z(a: int) -> sp.Symbol:
    """The z coordinate z^a of node a."""
    return _node("z", a, real=True)


def shape(a: int) -> sp.Symbol:
    """The shape function psi_a, named in a step's left-hand side."""
    return sp.Symbol(f"ψ_{a}")


def line_point(k: int, **assumptions: bool) -> sp.Symbol:
    """The point xi^(k) of a line rule, k numbered left to right."""
    return sp.Symbol(f"ξ^({k})", **(assumptions or {"real": True}))


def line_weight(k: int) -> sp.Symbol:
    """The weight omega^(k) of a line rule."""
    return sp.Symbol(f"ω^({k})", real=True)


def area_point(c: int, i: int) -> sp.Symbol:
    """Coordinate xi_i of point (c) of a rule over an area."""
    return sp.Symbol(f"ξ_{i}^({c})", real=True)


def area_weight(c: int) -> sp.Symbol:
    """The weight omega^(c) of point (c) of a rule over an area."""
    return sp.Symbol(f"ω^({c})", real=True)


def traction(i: str, a: int) -> sp.Symbol:
    """The prescribed traction component tbar_i at node a of an edge, tbar_i^a."""
    return sp.Symbol(f"tbar_{i}{SUPERSCRIPT[a]}", real=True)


def dof_column(n_nodes: int) -> sp.Matrix:
    """The element column d_e = [u^1, w^1, u^2, w^2, ...] of nodal values."""
    names: list[sp.Symbol] = []
    for a in range(1, n_nodes + 1):
        names.extend((_node("u", a, real=True), _node("w", a, real=True)))
    return sp.Matrix(names)


ELEMENT_LATEX_NAMES: dict[sp.Symbol, str] = {
    **{_node(n, a, real=True): f"{n}^{{{a}}}" for n in "xzuw" for a in NODES},
    **{traction(i, a): rf"\bar t_{i}^{{{a}}}" for i in "xz" for a in (1, 2)},
    LINE_POINT: r"\xi^{(k)}",
    LINE_WEIGHT: r"\omega^{(k)}",
    LINE_POINT_PRIME: r"\xi^{(k')}",
    LINE_WEIGHT_PRIME: r"\omega^{(k')}",
    CORNER[0]: r"\xi_1^a",
    CORNER[1]: r"\xi_2^a",
    DET_J: r"\det\mathbf{J}",
    JACOBIAN: r"\mathbf{J}",
    U_H: "u^h",
    W_H: "w^h",
    STRAIN_H: r"\boldsymbol{\varepsilon}_V^h",
    ENERGY_H: "U^h",
    CHI_H: r"\chi^h",
    STIFFNESS_H: "(EI)^h",
    NODAL_FORCES: r"\mathbf{k}_e\mathbf{d}_e",
    sp.Symbol("first missed degree"): r"\text{first missed degree}",
    sp.Symbol("p_max"): r"p_{\max}",
    sp.Symbol("law - stated"): r"\text{law} - \text{stated}",
    sp.Symbol("U_normal"): r"U_{\text{normal}}",
    sp.Symbol("U_shear"): r"U_{\text{shear}}",
    **{sp.Symbol(f"k_e(1, {b})"): rf"\mathbf{{k}}_e(1, {b})" for b in NODES},
    sp.Symbol("(BᵀDB b det J)_11"): (
        r"(\mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B} b \det\mathbf{J})_{11}"
    ),
}
