"""Tests for the checks on the comparison tables."""

from __future__ import annotations

import pytest

from app.compare.slenderness import RatioRow, ReactionRow
from app.compare.verify import ensure_comparison
from app.errors import CheckError

_RATIOS = (RatioRow(10, 1.0078, 1.0078), RatioRow(100, 1.00008, 1.00008))
_REACTIONS = (ReactionRow(100, 0.375, 0.375),)
_AGREEMENT = {"beam-simple-uniform": True, "beam-propped-uniform": False}


def test_consistent_tables_pass() -> None:
    # Property: matching rows and the expected agreement raise nothing.
    ensure_comparison(_RATIOS, _REACTIONS, _AGREEMENT)


def test_a_wrong_closed_form_raises() -> None:
    # Property: a closed form off by more than 1e-12 relative is a CheckError.
    wrong = (RatioRow(10, 1.0078, 1.0079), _RATIOS[1])
    with pytest.raises(CheckError, match="closed form"):
        ensure_comparison(wrong, _REACTIONS, _AGREEMENT)


def test_a_ratio_far_from_one_at_the_slenderest_row_raises() -> None:
    # Property: the last row must be within 1e-3 of 1.
    far = (_RATIOS[0], RatioRow(100, 1.01, 1.01))
    with pytest.raises(CheckError, match="L/h = 100"):
        ensure_comparison(far, _REACTIONS, _AGREEMENT)


def test_a_wrong_reaction_formula_raises() -> None:
    # Property: a reaction formula off by more than 1e-12 relative is a CheckError.
    with pytest.raises(CheckError, match="reaction"):
        ensure_comparison(_RATIOS, (ReactionRow(100, 0.375, 0.376),), _AGREEMENT)


def test_unexpected_agreement_raises() -> None:
    # Property: only the propped beam may differ.
    with pytest.raises(CheckError, match="beam-simple-uniform"):
        ensure_comparison(
            _RATIOS, _REACTIONS, {**_AGREEMENT, "beam-simple-uniform": False}
        )
    with pytest.raises(CheckError, match="beam-propped-uniform"):
        ensure_comparison(
            _RATIOS, _REACTIONS, {**_AGREEMENT, "beam-propped-uniform": True}
        )


def test_a_slender_propped_reaction_far_from_three_eighths_raises() -> None:
    # Property: at the slenderest row R_L / (q L) must be within 1e-3 of 3/8.
    far = (ReactionRow(10, 0.38, 0.38), ReactionRow(100, 0.38, 0.38))
    with pytest.raises(CheckError, match="3/8"):
        ensure_comparison(_RATIOS, far, _AGREEMENT)


@pytest.mark.parametrize("empty", ["ratios", "reactions"])
def test_an_empty_table_raises_a_check_error(empty: str) -> None:
    # Property: a table with no rows is a CheckError naming it, not a ValueError.
    ratios = () if empty == "ratios" else _RATIOS
    reactions = () if empty == "reactions" else _REACTIONS
    with pytest.raises(CheckError, match="no rows"):
        ensure_comparison(ratios, reactions, _AGREEMENT)
