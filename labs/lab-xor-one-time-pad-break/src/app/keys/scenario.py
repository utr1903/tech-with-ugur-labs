"""Before step 1 of the lecture, `make keys`: the choices a seed fixes.

The seed fixes only what is a choice, never a secret: here the length
of the short key. Every pad and the short key itself come from the
operating system (see `pads`), so the same seed gives the same story
but never the same secrets.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from app.tuning import REPEAT_LENGTHS


@dataclass(frozen=True)
class Scenario:
    """The public choices of one run."""

    seed: int
    repeat_length: int


def draw_scenario(seed: int) -> Scenario:
    """Draws the short key's length L for `seed`, the same every time."""
    # A generator built from an explicit label, never the global one, so
    # nothing else in the lab can disturb the draw.
    rng = random.Random(f"{seed}:scenario")
    # L is picked uniformly from the lengths the attack is measured on.
    return Scenario(seed=seed, repeat_length=rng.choice(REPEAT_LENGTHS))
