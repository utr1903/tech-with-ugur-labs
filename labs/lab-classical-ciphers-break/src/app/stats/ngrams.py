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
    if order < 1:
        raise AttackError(f"n-gram order must be at least 1, got {order}")
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} letters hold no {order}-gram")
    _check_letters(symbols)
    size = LETTERS**order
    tally = [0] * size
    # Read the first order-1 letters as the digits of the rolling index.
    top = LETTERS ** (order - 1)
    index = 0
    for s in symbols[: order - 1]:
        index = index * LETTERS + s
    # index = (index mod 26^(order-1)) * 26 + s: drop the oldest letter,
    # append the newest.
    for s in symbols[order - 1 :]:
        index = (index % top) * LETTERS + s
        tally[index] += 1
    total = len(symbols) - order + 1
    # An unseen n-gram scores log(0.01 / total), below any seen one
    # because every seen n-gram scores at least log(1 / total).
    floor = math.log(_UNSEEN_SHARE / total)
    # log P(g) = log(count_g / total); log P = floor when count_g = 0
    logs = tuple(math.log(c / total) if c else floor for c in tally)
    return NgramModel(order, logs, floor)


def fitness(symbols: Sequence[int], model: NgramModel) -> float:
    """Scores a text as the sum of the log-probabilities of its n-grams."""
    order = model.order
    if len(symbols) < order:
        raise AttackError(f"{len(symbols)} letters hold no {order}-gram")
    _check_letters(symbols)
    logs = model.log_probabilities
    top = LETTERS ** (order - 1)
    # Prime the rolling index with the first order-1 letters.
    index = 0
    for s in symbols[: order - 1]:
        index = index * LETTERS + s
    score = 0.0
    # Hot loop: no strings, one multiply and one lookup per letter.
    # fitness = sum over windows g of log P(g)
    for s in symbols[order - 1 :]:
        index = (index % top) * LETTERS + s
        score += logs[index]
    return score
