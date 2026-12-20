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
