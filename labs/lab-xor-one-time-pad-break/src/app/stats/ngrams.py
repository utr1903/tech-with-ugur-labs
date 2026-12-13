"""Step 3 of the lecture, crib-dragging: byte n-gram fitness.

Scoring candidate bytes by how English their byte groups look lets the
crib-dragger tell the true offset of a known phrase from a wrong one.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.errors import AttackError, CipherError
from app.tuning import UNSEEN_SHARE

# The alphabet is every byte value: an n-gram index is a base-256 number.
SYMBOLS = 256


@dataclass(frozen=True)
class NgramModel:
    """Log-probability of each n-gram seen, keyed by its base-256 number.

    An n-gram that never occurred is not stored; it scores `floor`. At
    order 3 a dense table would need 16.7 million slots.
    """

    order: int
    log_probabilities: Mapping[int, float]
    floor: float


def _check_bytes(symbols: Sequence[int]) -> None:
    """Refuses any symbol outside 0..255, the digits of the index."""
    # A symbol of 256 or more, or below 0, would land in another
    # n-gram's slot or outside the table; refuse it by name.
    bad = next((s for s in symbols if not 0 <= s < SYMBOLS), None)
    if bad is not None:
        raise CipherError(f"symbol {bad} is not a byte (0..{SYMBOLS - 1})")


def _check_windows(symbols: Sequence[int], order: int) -> None:
    """Refuses an order below 1 and a text too short to hold one window."""
    # An n-gram has at least one byte, and order 0 has no windows.
    if order < 1:
        raise AttackError(f"n-gram order must be at least 1, got {order}")
    # With fewer bytes than the order there is no window to count.
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} bytes hold no {order}-gram")
    # Reject anything that is not a byte now: it would corrupt the index.
    _check_bytes(symbols)


def _prime(symbols: Sequence[int], order: int) -> int:
    """Reads the first order-1 bytes as the digits of a rolling index."""
    # The rolling index needs the leading bytes before the first full
    # window exists; both the model and the score start from this value.
    index = 0
    for s in symbols[: order - 1]:
        index = index * SYMBOLS + s
    return index


def build_ngram_model(symbols: Sequence[int], order: int) -> NgramModel:
    """Counts every window of `order` bytes and stores log-probabilities."""
    _check_windows(symbols, order)
    # Only n-grams that occur get a slot, so a longer order stays small.
    tally: dict[int, int] = {}
    # 256^(order-1) is the value of the oldest byte's place in the index.
    top = SYMBOLS ** (order - 1)
    index = _prime(symbols, order)
    # index = (index mod 256^(order-1)) * 256 + s: drop the oldest byte,
    # append the newest.
    for s in symbols[order - 1 :]:
        index = (index % top) * SYMBOLS + s
        tally[index] = tally.get(index, 0) + 1
    # A text of N bytes holds N - order + 1 windows; this is the divisor
    # that turns counts into probabilities.
    total = len(symbols) - order + 1
    # An unseen n-gram scores log(UNSEEN_SHARE / total), below any seen one
    # because every seen n-gram scores at least log(1 / total).
    floor = math.log(UNSEEN_SHARE / total)
    # log p(g) = log(count of g / total) for every g seen
    logs = {g: math.log(c / total) for g, c in tally.items()}
    return NgramModel(order, logs, floor)


def fitness(symbols: Sequence[int], model: NgramModel) -> float:
    """Scores a text as the sum of the log-probabilities of its n-grams."""
    # The model fixes the window length, so the text is read in that size;
    # the lookup below trusts the index, so the same checks come first.
    order = model.order
    _check_windows(symbols, order)
    # Local names keep the hot loop free of attribute lookups.
    logs = model.log_probabilities
    # 256^(order-1) is the value of the oldest byte's place in the index.
    top = SYMBOLS ** (order - 1)
    index = _prime(symbols, order)
    # The sum of an empty set of windows is zero, so the total starts there.
    score = 0.0
    floor = model.floor
    # Hot loop: no strings, one multiply and one lookup per byte; an
    # n-gram missing from the table scores the floor.
    # F(m) = sum_j log p(g_j), over the windows g_j of the text
    for s in symbols[order - 1 :]:
        index = (index % top) * SYMBOLS + s
        score += logs.get(index, floor)
    return score
