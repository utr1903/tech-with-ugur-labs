"""Step 5 of the lecture, the repeating key: its length from Hamming distances.

Compare each sector with itself shifted by s bytes and count the bits
that differ. When the key length L divides s, the key cancels and the
distance is that of two prose bytes (about 2.6 bits per byte); at other
shifts two different key bytes are mixed in and it rises towards 4.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import AttackError
from app.tuning import CONFIDENT_DISTANCE, LENGTH_MARGIN, MAX_SHIFT
from app.xor.hamming import hamming


@dataclass(frozen=True)
class KeyLengthEstimate:
    """The guessed length, whether it is trusted, and the evidence."""

    length: int
    confident: bool
    # distances[s - 1] is the mean distance at shift s, in bits per byte.
    distances: tuple[float, ...]


def _distance(sectors: Sequence[bytes], shift: int) -> float:
    """Returns the bits per byte between each sector and itself moved by `shift`."""
    # Pool every sector, so each distance rests on thousands of bytes.
    bits = sum(hamming(s[:-shift], s[shift:]) for s in sectors)
    compared = sum(len(s) - shift for s in sectors)
    return bits / compared


def estimate_key_length(sectors: Sequence[bytes]) -> KeyLengthEstimate:
    """Estimates the key length from the distinct sectors of an image."""
    if len(sectors) < 2:
        raise AttackError("the key length needs at least two sectors to compare")
    # A shift as long as a sector would compare nothing with nothing.
    if min(len(s) for s in sectors) <= MAX_SHIFT:
        raise AttackError(
            f"sectors must be longer than the largest shift of {MAX_SHIFT} bytes"
        )
    # d_H(c_i, c_{i+s}) = d_H(m_i, m_{i+s}) when L divides s
    distances = tuple(_distance(sectors, s) for s in range(1, MAX_SHIFT + 1))
    lowest = min(distances)
    # Every multiple of L sits at the minimum; the smallest of them is L.
    # The margin absorbs the small spread between the multiples.
    length = next(
        s for s, d in enumerate(distances, start=1) if d <= lowest + LENGTH_MARGIN
    )
    # Prose pairs sit far below the 4 bits per byte of random bytes.
    return KeyLengthEstimate(length, lowest < CONFIDENT_DISTANCE, distances)
