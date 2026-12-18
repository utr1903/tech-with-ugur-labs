"""Tests for the slenderness sweep."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from structlog.testing import capture_logs

from app.compare import slenderness
from app.compare.slenderness import (
    SWEEP,
    closed_form_ratio,
    omega,
    propped_reaction_rows,
    ratio_rows,
    section_at,
)
from app.errors import CheckError
from app.logging_setup import Logger, get_logger
from app.reference.section import REFERENCE


def test_closed_form_worked_rows() -> None:
    # Property: the ratio reads 1.0078 at L/h = 10 and 1.1950 at L/h = 2.
    assert closed_form_ratio(10, poisson=0.3, shear_factor=5 / 6) == pytest.approx(
        1.0078, abs=5e-5
    )
    assert closed_form_ratio(2, poisson=0.3, shear_factor=5 / 6) == pytest.approx(
        1.195, abs=5e-5
    )


def test_section_at_sets_the_length_from_the_slenderness() -> None:
    # Property: L = s h with the height fixed.
    section = section_at(5)
    assert section.length == pytest.approx(0.5)
    assert section.height == REFERENCE.height


def test_solved_ratio_equals_the_closed_form(log: Logger) -> None:
    # Property: w_T(L) / w_EB(L) from the solutions equals the closed form.
    rows = ratio_rows(log=log)
    assert tuple(row.slenderness for row in rows) == SWEEP
    for row in rows:
        assert row.solved == pytest.approx(row.closed_form, rel=1e-12)


def test_ratios_decrease_to_one(log: Logger) -> None:
    # Property: the ratio falls monotonically with L/h and ends within 1e-3 of 1.
    values = [row.solved for row in ratio_rows(log=log)]
    assert values == sorted(values, reverse=True)
    assert values[-1] == pytest.approx(1, abs=1e-3)


def test_ratio_is_one_plus_three_omega() -> None:
    # Property: Omega = (1 + nu)/(6 kappa) (h/L)^2, so the ratio is 1 + 3 Omega.
    for s in SWEEP:
        section = section_at(s)
        expected = (1 + section.poisson) / (6 * section.shear_factor) / s**2
        assert omega(section) == pytest.approx(expected, rel=1e-12)
        ratio = closed_form_ratio(
            s, poisson=section.poisson, shear_factor=section.shear_factor
        )
        assert ratio == pytest.approx(1 + 3 * omega(section), rel=1e-12)


def test_propped_reaction_matches_the_formula_and_tends_to_three_eighths(
    log: Logger,
) -> None:
    # Property: R_L/(qL) = 0.375 (1+4 Omega)/(1+3 Omega), tending to 0.375.
    rows = propped_reaction_rows(log=log)
    for row in rows:
        assert row.solved == pytest.approx(row.by_formula, rel=1e-12)
    assert rows[-1].solved == pytest.approx(0.375, abs=1e-3)
    assert rows[0].solved > rows[-1].solved


def _broken(*_args: object, **_kwargs: object) -> None:
    """Stands in for a solver that fails for a reason the lab did not foresee."""
    raise ZeroDivisionError("boom")


@pytest.mark.parametrize("rows", [ratio_rows, propped_reaction_rows])
def test_a_failure_is_logged_once_and_raised_as_a_check_error(
    monkeypatch: pytest.MonkeyPatch, rows: Callable[..., object]
) -> None:
    # Property: an unforeseen failure gives one error line and a CheckError.
    monkeypatch.setattr(slenderness, "solve_case", _broken)
    with capture_logs() as logs, pytest.raises(CheckError, match="boom"):
        rows(log=get_logger())
    failed = [entry for entry in logs if entry["log_level"] == "error"]
    assert [entry["event"].endswith("failed.") for entry in failed] == [True]
