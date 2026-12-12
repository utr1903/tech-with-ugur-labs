"""Breaking substitution with n-gram fitness.

Scoring a decryption by how English its letter groups look lets a hill
climber tell a better substitution key from a worse one.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.ciphers.alphabet import LETTERS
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


def _check_letters(symbols: Sequence[int]) -> None:
    """Raises `AttackError` unless every symbol is one of the 26 letters."""
    # The base-26 index below is only valid for digits 0..25.
    if min(symbols) < 0 or max(symbols) >= LETTERS:
        raise AttackError("n-gram scoring accepts only the symbols 0..25")


def build_ngram_model(symbols: Sequence[int], order: int) -> NgramModel:
    """Counts every window of `order` letters and stores log-probabilities."""
    # An n-gram has at least one letter, and order 0 has no windows.
    if order < 1:
        raise AttackError(f"n-gram order must be at least 1, got {order}")
    # With fewer letters than the order there is no window to count.
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} letters hold no {order}-gram")
    # Reject non-letters now: they would corrupt the base-26 index.
    _check_letters(symbols)
    # One slot per possible n-gram, 26^order of them, all starting at 0.
    size = LETTERS**order
    tally = [0] * size
    # 26^(order-1) is the value of the oldest letter's place in the index.
    # The first order-1 letters are then read as digits of the rolling index.
    top = LETTERS ** (order - 1)
    index = 0
    for s in symbols[: order - 1]:
        index = index * LETTERS + s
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
    # log P(g) = log(count_g / total); log P = floor when count_g = 0
    logs = tuple(math.log(c / total) if c else floor for c in tally)
    return NgramModel(order, logs, floor)


def fitness(symbols: Sequence[int], model: NgramModel) -> float:
    """Scores a text as the sum of the log-probabilities of its n-grams."""
    # The model fixes the window length, so the text is read in that size.
    order = model.order
    # With fewer letters than the order there is no window to score.
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} letters hold no {order}-gram")
    # The lookup below trusts the index, so refuse non-letters first.
    _check_letters(symbols)
    # Local names keep the hot loop free of attribute lookups.
    logs = model.log_probabilities
    # 26^(order-1) is the value of the oldest letter's place in the index.
    top = LETTERS ** (order - 1)
    # Prime the rolling index with the first order-1 letters.
    index = 0
    for s in symbols[: order - 1]:
        index = index * LETTERS + s
    # Running total of the log-probabilities, starting from no evidence.
    score = 0.0
    # Hot loop: no strings, one multiply and one lookup per letter.
    # fitness = sum over windows g of log P(g)
    for s in symbols[order - 1 :]:
        index = (index % top) * LETTERS + s
        score += logs[index]
    return score
