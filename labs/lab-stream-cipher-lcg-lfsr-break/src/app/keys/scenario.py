"""Before step 1 of the lecture, `make keys`: the choices a seed fixes.

The seed fixes only what is a choice, never a secret: here the length
of the LFSR. Every key comes from the operating system (see `draw`), so
the same seed gives the same story but never the same secrets.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.errors import SettingsError
from app.tuning import LFSR_LENGTHS


@dataclass(frozen=True)
class Scenario:
    """The public choices of one run."""

    seed: int
    lfsr_length: int


def parse_seed(text: str) -> int:
    """Reads the seed as typed: a whole number of 1 or more, digits only."""
    # Checked here rather than by argparse, so "abc", "", "-3" or "0" is
    # one reader line and not a usage message.
    if not (text.isascii() and text.isdigit()) or int(text) < 1:
        raise SettingsError(
            f"SEED must be a whole number of 1 or more, such as SEED=1, not {text!r}"
        )
    return int(text)


def draw_scenario(seed: int) -> Scenario:
    """Picks the LFSR length L for `seed`, the same every time."""
    if seed < 1:
        raise SettingsError(f"the seed must be 1 or more, not {seed}")
    # Seeds 1 to 4 meet every length once, so a walk over a few seeds
    # shows each register size: L = LFSR_LENGTHS[(seed - 1) mod 4].
    return Scenario(seed, LFSR_LENGTHS[(seed - 1) % len(LFSR_LENGTHS)])
