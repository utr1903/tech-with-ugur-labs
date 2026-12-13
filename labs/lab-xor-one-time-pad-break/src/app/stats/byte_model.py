"""Steps 2, 3 and 5 of the lecture: how often each byte value occurs in prose.

The proof of step 2 counts with these frequencies as its prior; the
column solve scores a guess by byte frequency; the repeating-key attack
compares its Hamming distance with the one the frequencies predict.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.errors import AttackError
from app.tuning import UNSEEN_SHARE

# Every byte value 0..255 is a possible symbol.
SYMBOLS = 256


@dataclass(frozen=True)
class ByteModel:
    """Counts, total and log-probability of each of the 256 byte values."""

    counts: tuple[int, ...]
    total: int
    log_prob: tuple[float, ...]


def build_byte_model(data: bytes) -> ByteModel:
    """Counts each byte value in `data` and stores its log-probability."""
    # p(x) = count / total needs a total above zero; an empty text has
    # no frequencies to learn.
    if not data:
        raise AttackError("there is no text to count bytes in")
    # One slot per byte value, each starting at zero.
    tally = [0] * SYMBOLS
    for byte in data:
        tally[byte] += 1
    total = len(data)
    # log p(x) = log(count of x / total); a byte never seen gets
    # log(UNSEEN_SHARE / total), below every seen byte.
    logs = tuple(
        math.log(c / total) if c else math.log(UNSEEN_SHARE / total) for c in tally
    )
    return ByteModel(tuple(tally), total, logs)


def bit_probabilities(model: ByteModel) -> tuple[float, ...]:
    """Returns p_b, the chance that bit b of a random prose byte is 1, b = 0..7."""
    # p_b = (bytes with bit b set, counted with multiplicity) / total
    return tuple(
        sum(c for value, c in enumerate(model.counts) if value >> b & 1) / model.total
        for b in range(8)
    )


def expected_hamming_per_byte(model: ByteModel) -> float:
    """Returns the mean bit distance between two independent prose bytes."""
    # Two independent bytes differ in bit b with chance 2 p_b (1 - p_b);
    # E[d_H] = sum_b 2 p_b (1 - p_b)
    return sum(2 * p * (1 - p) for p in bit_probabilities(model))
