"""Step 2 of the lecture, breaking substitution: n-gram fitness.

Scoring a decryption by how English its letter groups look lets a hill
climber tell a better substitution key from a worse one.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.ciphers.alphabet import LETTERS, check_symbols
from app.errors import AttackError

# An n-gram never seen is given this share of one occurrence, so it
# scores badly but not minus infinity.
_UNSEEN_SHARE = 0.01


@dataclass(frozen=True)
class NgramModel:
    """Log-probability of every n-gram, indexed by its base-26 number."""

    order: int
    log_probabilities: tuple[float, ...]
    floor: float


def _prime(symbols: Sequence[int], order: int) -> int:
    """Reads the first order-1 letters as the digits of a rolling index."""
    # The rolling index needs the leading letters before the first full
    # window exists; both the model and the score start from this value.
    index = 0
    for s in symbols[: order - 1]:
        index = index * LETTERS + s
    return index


def build_ngram_model(symbols: Sequence[int], order: int) -> NgramModel:
    """Counts every window of `order` letters and stores log-probabilities."""
    # An n-gram has at least one letter, and order 0 has no windows.
    if order < 1:
        raise AttackError(f"n-gram order must be at least 1, got {order}")
    # With fewer letters than the order there is no window to count.
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} letters hold no {order}-gram")
    # Reject non-letters now: they would corrupt the base-26 index.
    check_symbols(symbols, LETTERS)
    # One slot per possible n-gram, 26^order of them; a count is only
    # ever added to, so every slot must begin at zero.
    size = LETTERS**order
    tally = [0] * size
    # 26^(order-1) is the value of the oldest letter's place in the index.
    top = LETTERS ** (order - 1)
    index = _prime(symbols, order)
    # index = (index mod 26^(order-1)) * 26 + s: drop the oldest letter,
    # append the newest.
    for s in symbols[order - 1 :]:
        index = (index % top) * LETTERS + s
        tally[index] += 1
    # A text of N letters holds N - order + 1 windows; this is the divisor
    # that turns counts into probabilities.
    total = len(symbols) - order + 1
    # An unseen n-gram scores log(0.01 / total), below any seen one
    # because every seen n-gram scores at least log(1 / total).
    floor = math.log(_UNSEEN_SHARE / total)
    # log p(g) = log(count of g / total); log p(g) = floor when g is unseen
    logs = tuple(math.log(c / total) if c else floor for c in tally)
    return NgramModel(order, logs, floor)


def fitness(symbols: Sequence[int], model: NgramModel) -> float:
    """Scores a text as the sum of the log-probabilities of its n-grams."""
    # The model fixes the window length, so the text is read in that size.
    order = model.order
    # An order below 1 has no window and would corrupt the index maths.
    if order < 1:
        raise AttackError(f"n-gram order must be at least 1, got {order}")
    # With fewer letters than the order there is no window to score.
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} letters hold no {order}-gram")
    # The lookup below trusts the index, so refuse non-letters first.
    check_symbols(symbols, LETTERS)
    # Local names keep the hot loop free of attribute lookups.
    logs = model.log_probabilities
    # 26^(order-1) is the value of the oldest letter's place in the index.
    top = LETTERS ** (order - 1)
    index = _prime(symbols, order)
    # The sum of an empty set of windows is zero, so the total starts there.
    score = 0.0
    # Hot loop: no strings, one multiply and one lookup per letter.
    # F(m) = sum_j log p(g_j), over the windows g_j of the text
    for s in symbols[order - 1 :]:
        index = (index % top) * LETTERS + s
        score += logs[index]
    return score
