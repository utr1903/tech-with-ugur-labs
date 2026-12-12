"""Steps 3 and 5 of the lecture: finding the Vigenere key length.

With the right length L, every column of letters shares one shift and
looks like English, so its index of coincidence is high.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.attacks.kasiski import divisor_votes, repeat_distances
from app.ciphers.alphabet import LETTERS, check_symbols
from app.errors import AttackError
from app.stats.coincidence import index_of_coincidence
from app.tuning import COLUMN_IC_THRESHOLD, MIN_COLUMN_LETTERS


@dataclass(frozen=True)
class KeyLengthEstimate:
    """The chosen key length and the evidence per candidate length.

    `confident` is true only if the chosen length reached the threshold
    and its columns hold enough letters for their index to mean anything.
    Both tuples are indexed by candidate length; slot 0 is unused. A
    length with no usable column (every column under two letters) is
    recorded as 0.0 in `column_index`.
    """

    length: int
    confident: bool
    column_index: tuple[float, ...]
    kasiski_votes: tuple[int, ...]


def pool_columns(
    messages: Sequence[Sequence[int]], length: int
) -> tuple[tuple[int, ...], ...]:
    """Groups the letters at the same key position across all messages."""
    # The key restarts at position 0 in every message, so a letter's
    # key position is its index within its own message, mod L.
    columns: list[list[int]] = [[] for _ in range(length)]
    for message in messages:
        for i, symbol in enumerate(message):
            columns[i % length].append(symbol)
    return tuple(tuple(column) for column in columns)


def _mean_column_index(messages: Sequence[Sequence[int]], length: int) -> float | None:
    """Averages the columns' indices, or None if no column has two letters."""
    # A column of fewer than two letters has no pair to compare.
    usable = [c for c in pool_columns(messages, length) if len(c) >= 2]
    if not usable:
        return None
    # mean = (sum over usable columns j of kappa(column_j)) / their number
    return sum(index_of_coincidence(c, LETTERS) for c in usable) / len(usable)


def estimate_key_length(
    messages: Sequence[Sequence[int]], *, max_length: int
) -> KeyLengthEstimate:
    """Picks the smallest length whose columns look like English."""
    # Both the candidates and the data must exist to estimate anything.
    if max_length < 1:
        raise AttackError(f"max_length must be at least 1, got {max_length}")
    total = sum(len(m) for m in messages)
    if total < 2:
        raise AttackError("estimating a key length needs at least two letters")
    for message in messages:
        check_symbols(message, LETTERS)
    # Mean column index per candidate length L; a length without a usable
    # column scores 0.0 and so can never reach the threshold.
    means = [
        _mean_column_index(messages, length) for length in range(1, max_length + 1)
    ]
    scores = [0.0 if m is None else m for m in means]
    # Shown to the reader beside the index; it does not decide the length.
    votes = divisor_votes(repeat_distances(messages), max_length)
    # The smallest length that reaches kappa >= threshold wins: its
    # multiples reach it too, but they only repeat the same key.
    reached = [
        length for length, s in enumerate(scores, start=1) if s >= COLUMN_IC_THRESHOLD
    ]
    if reached:
        length = reached[0]
        # A column of a dozen letters can look English by chance, so the
        # length is trusted only if total / L >= MIN_COLUMN_LETTERS.
        confident = total >= MIN_COLUMN_LETTERS * length
    else:
        # No length is convincing: report the best guess, flagged weak.
        length, confident = scores.index(max(scores)) + 1, False
    return KeyLengthEstimate(length, confident, (0.0, *scores), votes)
