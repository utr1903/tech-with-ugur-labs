"""Step 5 of the lecture, `make theory`, items 1 and 2: counting every case.

Both items step every key of a small size and compare the count with
the theorem the attacks rely on: Hull-Dobell for the period of an LCG,
phi(2^L - 1) / L for the tap sets of maximal period. Each ends with the
check it makes, as a yes or no line.
"""

from __future__ import annotations

from app.commands.render import table
from app.output import write_line
from app.theory.lcg_count import count_full_period
from app.theory.lfsr_count import count_maximal
from app.tuning import LFSR_COUNT_LENGTHS

# The modulus of item 1: small enough to step all mu * mu pairs.
LCG_COUNT_MODULUS = 2**8


def check_line(text: str, held: bool) -> bool:
    """Writes one computed check as yes or no and returns whether it held."""
    write_line(f"{text}: {'yes' if held else 'no'}")
    return held


def item_period() -> bool:
    """Item 1: steps every (alpha, beta) modulo 2^8 and compares with Hull-Dobell."""
    write_line("1. Period of the LCG modulo 2^8")
    write_line(
        "Every pair (alpha, beta) is stepped from the state 0 until it returns; "
        "a full period is a return after exactly 2^8 steps and not before. "
        "The count is compared with the Hull-Dobell conditions."
    )
    result = count_full_period(LCG_COUNT_MODULUS)
    table(
        ["pairs", "full period", "Hull-Dobell holds", "disagree"],
        [
            [
                str(result.pairs),
                str(result.full_period),
                str(result.predicted),
                str(result.disagreements),
            ]
        ],
    )
    # The stepped count equals the predicted one, pair by pair.
    return check_line(
        "The stepped count equals the Hull-Dobell count, pair by pair",
        result.disagreements == 0 and result.full_period == result.predicted,
    )


def item_taps() -> bool:
    """Item 2: steps every tap set of each length and counts the maximal ones."""
    write_line("2. Tap sets with the maximal period 2^L - 1")
    write_line(
        "Every tap set of length L (tau_L = 1, the other L - 1 taps free) is "
        "stepped from the window 1 until it returns; the count of those taking "
        "exactly 2^L - 1 steps is compared with phi(2^L - 1) / L."
    )
    rows = []
    results = [count_maximal(length) for length in LFSR_COUNT_LENGTHS]
    for result in results:
        rows.append(
            [
                str(result.length),
                str(result.tap_sets),
                str(result.maximal),
                str(result.predicted),
            ]
        )
    table(["L", "tap sets", "maximal", "phi(2^L - 1) / L"], rows)
    return check_line(
        "The count equals phi(2^L - 1) / L at every length",
        all(r.maximal == r.predicted for r in results),
    )
