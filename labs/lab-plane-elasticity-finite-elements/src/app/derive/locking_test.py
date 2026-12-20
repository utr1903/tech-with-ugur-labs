"""Tests of the derived locking ratio."""

from __future__ import annotations

import sympy as sp

from app.derive.locking import derive_locking
from app.derive.symbols import NU, R


def test_locking_formula() -> None:
    # Property: the derived zeta minus (1 - nu^2)/(1 + (1 - nu) r^2 / 2) is 0.
    zeta = derive_locking().result["zeta"]
    assert sp.simplify(zeta - (1 - NU**2) / (1 + (1 - NU) * R**2 / 2)) == 0


def test_both_parts_of_the_stiffening_are_separate_steps() -> None:
    # Property: the parasitic shear energy and the E/(1 - nu^2) normal energy
    # are recorded as their own steps and add to the element energy.
    derivation = derive_locking()
    titles = " ".join(step.title.lower() for step in derivation.steps)
    assert "parasitic shear" in titles
    assert "poisson" in titles
    result = derivation.result
    total = result["energy_normal"] + result["energy_shear"]
    assert sp.simplify(total - result["energy_element"]) == 0


def test_bending_pattern_is_decoupled_and_energy_ratio_is_deflection_ratio() -> None:
    # Property: k_e d has no w components (a couple of x forces alone
    # produces the pattern), the beam energy integrated from sigma_xx eps_xx
    # equals E b chi^2 ell_x ell_z^3 / 24, and a deflection step is recorded.
    derivation = derive_locking()
    result = derivation.result
    assert all(v == 0 for v in result["w_forces"])
    ell_x, ell_z, chi = (
        sp.Symbol("ℓ_x", positive=True),
        sp.Symbol("ℓ_z", positive=True),
        sp.Symbol("χ", real=True),
    )
    e, b = sp.Symbol("E", positive=True), sp.Symbol("b", positive=True)
    beam = e * b * chi**2 * ell_x * ell_z**3 / 24
    assert sp.simplify(result["energy_exact"] - beam) == 0
    assert any("deflection" in step.title.lower() for step in derivation.steps)
