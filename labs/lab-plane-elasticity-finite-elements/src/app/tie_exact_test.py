"""The tie for the exact solutions: SymPy fields against `plane_key`.

Lives outside both packages: `app.derive` rebuilds each field from its
closed form and never imports `plane_key`; only this test compares them.
"""

from __future__ import annotations

import pytest
import sympy as sp

from app import reference as ref
from app.derive.element_symbols import ROOT
from app.derive.exact import CASES, exact_field
from app.derive.link import derive_part_1_link
from app.derive.locking import derive_locking
from app.derive.symbols import NU, SECOND_MOMENT, E, H, L, M, P, R, X, Z
from app.study.locking import predicted_ratio
from plane_key import SOLUTIONS

SHEAR_ROOT = (
    ref.END_SHEAR
    * ref.HEIGHT**2
    / (8 * ref.SECOND_MOMENT * ref.YOUNGS_MODULUS / (2 * (1 + ref.POISSON)))
)
# plane_key's parameter names and the numbers of the lab's cases
VALUES = {
    "E": ref.YOUNGS_MODULUS,
    "nu": ref.POISSON,
    "I": ref.SECOND_MOMENT,
    "M": ref.END_MOMENT,
    "P": ref.END_SHEAR,
    "L": ref.SHEAR_LENGTH,
    "h": ref.HEIGHT,
}
SYMBOLS = {"E": E, "nu": NU, "I": SECOND_MOMENT, "M": M, "P": P, "L": L, "h": H}
POINTS = ((0.01, 0.03), (0.02, -0.04), (0.05, 0.011), (0.07, -0.02), (0.09, 0.045))
FIELDS = ("u", "w", "sigma_xx", "sigma_zz", "sigma_xz")


# Every case once; the end shear with both root constants
CASE_ROOTS = [(case, 0.0) for case in CASES] + [("cantilever-end-shear", SHEAR_ROOT)]


@pytest.mark.parametrize(("case", "root"), CASE_ROOTS)
def test_exact_matches_plane_key(case: str, root: float) -> None:
    # Property: every field of every case equals plane_key's at 5 sample
    # points to 1e-12 relative (end shear with both root constants).
    module = SOLUTIONS[case]
    kwargs = {name: VALUES[name] for name in module.PARAMETERS if name != "root"}
    numbers = {SYMBOLS[name]: value for name, value in kwargs.items()}
    if "root" in module.PARAMETERS:
        kwargs["root"] = root
        numbers[ROOT] = root
    field = exact_field(case)
    for x, z in POINTS:
        for name in FIELDS:
            derived = float(field[name].subs(numbers).subs({X: x, Z: z}))
            want = getattr(module, name)(x, z, **kwargs)
            assert derived == pytest.approx(want, rel=1e-12, abs=1e-30), (name, x, z)


def test_locking_formula_equals_the_study_prediction() -> None:
    # Property: the derived zeta at nu = 0.3 equals the study's predicted ratio
    # for r = 0.5, 1, 2, 4, 8 to 1e-15.
    zeta = derive_locking().result["zeta"]
    for r in (0.5, 1.0, 2.0, 4.0, 8.0):
        derived = float(zeta.subs({NU: sp.Rational(3, 10), R: sp.nsimplify(r)}))
        assert derived == pytest.approx(predicted_ratio(r), rel=1e-15)


def test_part_1_link_matches_plane_key_tip() -> None:
    # Property: plane_key's tip w(L, 0) minus P L^3/(3 E I) is the derived
    # coefficient times P L/(G A), for both root conditions, to 1e-12.
    module = SOLUTIONS["cantilever-end-shear"]
    coefficients = derive_part_1_link().result["shear_coefficient"]
    g = ref.YOUNGS_MODULUS / (2 * (1 + ref.POISSON))
    unit = ref.END_SHEAR * ref.SHEAR_LENGTH / (g * ref.WIDTH * ref.HEIGHT)
    bending = (
        ref.END_SHEAR
        * ref.SHEAR_LENGTH**3
        / (3 * ref.YOUNGS_MODULUS * ref.SECOND_MOMENT)
    )
    kwargs = {name: VALUES[name] for name in module.PARAMETERS if name != "root"}
    for condition, root in (("root slope", 0.0), ("root section", SHEAR_ROOT)):
        tip = module.w(ref.SHEAR_LENGTH, 0.0, root=root, **kwargs)
        assert tip - bending == pytest.approx(
            float(coefficients[condition]) * unit, rel=1e-12, abs=1e-12 * bending
        )
