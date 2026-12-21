"""Lecture: the link to part 1: the tip deflection and the shear term it carries.

The end-shear field holds a constant c that fixes the rigid rotation at
the root. Its tip deflection is w(L, 0) = P L^3 / (3 E I) + c L, (59):
the Euler-Bernoulli value plus a shear term that depends on how the
root is held. Measured in units of P L / (G A) the shear coefficient is
0 or 3/2; part 1's Timoshenko beam has 1/kappa = 6/5.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import AREA, ROOT, G
from app.derive.exact_fields import SHEAR_MODULUS, closed_form
from app.derive.model import Derivation, Step
from app.derive.symbols import SECOND_MOMENT, B, H, L, P, X, Z

KAPPA = sp.Rational(5, 6)  # part 1's shear correction factor of a rectangle
SECTION = {SECOND_MOMENT: B * H**3 / 12, AREA: B * H}
UNIT = P * L / (G * AREA)


def _conditions(u: sp.Expr, w: sp.Expr) -> dict[str, tuple[sp.Eq, sp.Expr]]:
    """Each root condition at the centroid, written out, and the c it gives."""
    found = {}
    for name, field, letter, along in (
        ("root slope", w, "w", X),
        ("root section", u, "u", Z),
    ):
        slope = sp.diff(field, along).subs({X: 0, Z: 0})
        named = sp.Subs(sp.Derivative(sp.Function(letter)(X, Z), along), (X, Z), (0, 0))
        found[name] = (sp.Eq(named, slope), sp.solve(sp.Eq(slope, 0), ROOT)[0])
    return found


def derive_part_1_link() -> Derivation:
    """w(L, 0) with c; c for both root conditions; c L in P L / (G A)."""
    field = closed_form("cantilever-end-shear")
    u, w = field["u"], field["w"]
    # (59) w(L, 0) = P L^3 / (3 E I) + c L
    tip = sp.expand(w.subs({X: L, Z: 0}))
    conditions = _conditions(u, w)
    coefficients = {
        name: sp.simplify((c * L / UNIT).subs(SECTION))
        for name, (_, c) in conditions.items()
    }
    at_root = (sp.simplify(u.subs({X: 0, Z: 0})), sp.simplify(w.subs({X: 0, Z: 0})))
    steps = (
        Step(
            "The tip deflection (59)",
            (sp.Eq(sp.Function("w")(L, 0), tip),),
            "From the end-shear field at x = L, z = 0; u = w = 0 at the root "
            "centroid whatever c is.",
        ),
        Step(
            "Root condition 1: the axis is horizontal, w_,x = 0",
            (conditions["root slope"][0], sp.Eq(ROOT, conditions["root slope"][1])),
            "Timoshenko and Goodier's first choice, and the lab's case: no shear "
            "term at the tip.",
        ),
        Step(
            "Root condition 2: the root section is vertical, u_,z = 0",
            (conditions["root section"][0], sp.Eq(ROOT, conditions["root section"][1])),
            "The other classic choice: the shear slope shows at the tip.",
        ),
        Step(
            "The shear term in units of P L / (G A)",
            tuple(
                sp.Eq(sp.Symbol(f"c_{n}") * L, sp.Mul(v, UNIT, evaluate=False))
                for n, v in enumerate(coefficients.values(), 1)
            ),
            "c_1, c_2 of the two conditions, with A = b h and I = b h^3 / 12: 0 "
            "and 3/2.",
        ),
        Step(
            "Part 1's Timoshenko beam",
            (sp.Eq(1 / sp.Symbol("kappa", positive=True), 1 / KAPPA),),
            "Part 1's tip shear term is P L / (kappa G A) with kappa = 5/6; "
            "the plane solution brackets it between 0 and 3/2, set by the root.",
        ),
    )
    return Derivation(
        topic="part-1-link",
        title="The plane cantilever and part 1's beams",
        steps=steps,
        result={
            "tip": tip.subs(G, SHEAR_MODULUS),
            "root_constant": {k: c for k, (_, c) in conditions.items()},
            "shear_coefficient": coefficients,
            "timoshenko": 1 / KAPPA,
            "at_root": at_root,
        },
    )
