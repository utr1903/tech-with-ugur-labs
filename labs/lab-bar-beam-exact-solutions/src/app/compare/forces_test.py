"""Tests for the comparison of V and M in the two theories."""

from __future__ import annotations

import pytest

from app.cases.catalogue import CASES, case_named
from app.compare.forces import forces_agree
from app.logging_setup import Logger

_BEAMS = [case.name for case in CASES if case.structure == "beam"]


@pytest.mark.parametrize("name", _BEAMS[:5])
def test_statically_determinate_and_symmetric_cases_agree(
    log: Logger, name: str
) -> None:
    # Property: V and M are the same expressions in both theories.
    assert forces_agree(case_named(name), log=log)


def test_the_propped_beam_differs(log: Logger) -> None:
    # Property: the statically indeterminate propped beam has different V and M.
    assert not forces_agree(case_named("beam-propped-uniform"), log=log)
