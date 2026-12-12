"""Breaking Caesar with letter statistics: counting letters.

Every attack starts from how often each symbol occurs. This module
tallies symbols and turns a text into a model of relative frequencies.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.ciphers.alphabet import LETTERS, check_symbols
from app.errors import AttackError


@dataclass(frozen=True)
class LetterModel:
    """Relative frequency p_i of every symbol, indexed by the symbol."""

    probabilities: tuple[float, ...]


def counts(symbols: Sequence[int], n: int) -> tuple[int, ...]:
    """Returns n_i, how often each symbol i in 0..n-1 occurs in `symbols`."""
    # A symbol outside 0..n-1 would index past the tally, so refuse it.
    check_symbols(symbols, n)
    # Counts only ever go up, so every symbol's counter must begin at zero.
    tally = [0] * n
    # n_i = number of positions j with symbols_j = i
    for s in symbols:
        tally[s] += 1
    return tuple(tally)


def build_letter_model(symbols: Sequence[int]) -> LetterModel:
    """Builds the relative letter frequencies of a text over A-Z."""
    # Without any letter there is no share to compute (division by 0).
    if len(symbols) == 0:
        raise AttackError("a letter model needs at least one letter")
    # Raw counts first: the probabilities are derived from them.
    tally = counts(symbols, LETTERS)
    # N is the divisor that turns each count into a share.
    total = len(symbols)
    # p_i = n_i / N
    return LetterModel(tuple(c / total for c in tally))
