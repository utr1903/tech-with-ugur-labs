"""Checks for drawing the scenario from a seed."""

from __future__ import annotations

from app.keys.scenario import draw_scenario
from app.tuning import REPEAT_LENGTHS


def test_scenario_is_repeatable_and_in_range() -> None:
    # Property: one seed gives one scenario, with L inside the measured lengths.
    assert draw_scenario(3) == draw_scenario(3)
    assert draw_scenario(3).seed == 3
    assert all(draw_scenario(s).repeat_length in REPEAT_LENGTHS for s in range(50))


def test_scenario_varies_with_the_seed() -> None:
    # Property: different seeds do not all give the same L.
    assert len({draw_scenario(s).repeat_length for s in range(50)}) > 1
