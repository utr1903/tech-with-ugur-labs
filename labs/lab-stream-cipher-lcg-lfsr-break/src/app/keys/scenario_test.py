"""Checks for the choices a seed fixes."""

from __future__ import annotations

import pytest

from app.errors import SettingsError
from app.keys.scenario import Scenario, draw_scenario
from app.tuning import LFSR_LENGTHS


def test_seeds_one_to_four_meet_every_length_once() -> None:
    # Property: L = LFSR_LENGTHS[(seed - 1) mod 4], so four seeds cover all four.
    assert LFSR_LENGTHS == (61, 89, 107, 127)
    assert [draw_scenario(seed).lfsr_length for seed in (1, 2, 3, 4)] == [
        61,
        89,
        107,
        127,
    ]
    assert draw_scenario(5) == Scenario(5, 61)


def test_a_seed_below_one_is_refused_in_one_line() -> None:
    # Property: seed 0 or a negative seed is a reader error, not a silent choice.
    for seed in (0, -3):
        with pytest.raises(SettingsError, match="1 or more"):
            draw_scenario(seed)
