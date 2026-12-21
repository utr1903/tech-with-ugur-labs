"""Tests of the three exact solutions, rebuilt in SymPy."""

from __future__ import annotations

import pytest

from app.derive.exact import CASES, derive_exact
from app.errors import CaseError


@pytest.mark.parametrize("case", CASES)
def test_exact_solutions_satisfy_equations(case: str) -> None:
    # Property: equilibrium, the plane-stress law and the traction conditions
    # leave residuals that simplify to 0, for every case.
    result = derive_exact(case).result
    for key in ("residual_equilibrium", "residual_law", "residual_traction"):
        assert all(r == 0 for r in result[key]), (key, result[key])
    assert result["residual_equilibrium"]
    assert result["residual_law"]


def test_unknown_case_is_refused() -> None:
    # Property: a case name the lab does not have is a CaseError naming the cases.
    with pytest.raises(CaseError, match="cantilever-end-shear"):
        derive_exact("plate")
