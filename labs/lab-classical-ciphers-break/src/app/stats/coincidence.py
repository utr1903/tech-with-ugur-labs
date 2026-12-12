"""Step 3 of the lecture, breaking Vigenere: the index of coincidence.

The chance that two random positions hold the same symbol is high for
English and falls towards 1/n as a longer Vigenere key flattens it.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import AttackError
from app.stats.frequencies import counts


def index_of_coincidence(symbols: Sequence[int], n: int) -> float:
    """Returns the probability that two distinct positions match."""
    # N is the text length, the basis of the N(N-1) ordered pairs.
    total = len(symbols)
    # A pair of distinct positions needs N >= 2, else N(N-1) = 0.
    if total < 2:
        raise AttackError("the index of coincidence needs at least two symbols")
    # Sum the integers first and divide once, so the result is exact
    # for any relabelling of the letters.
    matches = sum(c * (c - 1) for c in counts(symbols, n))
    # kappa = sum_i n_i (n_i - 1) / (N (N - 1))
    return matches / (total * (total - 1))


def expected_index(length: int, period: int, kappa_plain: float, n: int) -> float:
    """Predicts the index of a Vigenere text of key length `period`."""
    # The formula divides by L(N-1), which needs at least two letters.
    if length < 2:
        raise AttackError(f"a text of {length} letters has no pair of positions")
    # Positions L apart share a key letter; the period must fit the text.
    if not 1 <= period <= length:
        raise AttackError(
            f"period {period} is not between 1 and the text length {length}"
        )
    # L(N-1) is the shared denominator of both shares below.
    denominator = period * (length - 1)
    # Same key letter: the pair matches like English, with kappa_plain.
    same = (length - period) / denominator
    # Different key letters: the pair matches like random text, with 1/n.
    different = (period - 1) * length / denominator
    # E[kappa] = (N-L)/(L(N-1)) kappa_plain + (L-1)N/(L(N-1)) (1/n)
    return same * kappa_plain + different * (1 / n)
