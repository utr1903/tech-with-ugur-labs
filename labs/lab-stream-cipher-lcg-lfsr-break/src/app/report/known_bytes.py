"""Closing step of the lecture: how many known bytes each attack needs.

For each generator, many fresh keys are drawn; Eve's solver is given only
the first k keystream bytes (what a known plaintext of k bytes at the
start of a message gives her) and counted as successful when the
generator it returns produces the next 64 keystream bytes exactly. The
acceptance rules (the minimum words, the 64-bit margin) are the solver's
own: where it refuses for lack of data the count is simply 0.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial

from app.attacks.known_solve import solve_known
from app.errors import AttackError
from app.keys.draw import (
    Entropy,
    draw_lcg_public,
    draw_lcg_secret,
    draw_lfsr,
)
from app.keystream.generator import GeneratorKey, keystream
from app.tuning import LFSR_LENGTHS, PREDICTED_BYTES


@dataclass(frozen=True)
class Column:
    """One generator of the table: how a key is drawn and which rule Eve uses."""

    name: str
    draw: Callable[[Entropy], GeneratorKey]
    public_modulus: bool  # the wire's public-modulus solve is allowed


@dataclass(frozen=True)
class RecoveryRow:
    """How many trials were recovered from `known_bytes` known keystream bytes."""

    known_bytes: int
    trials: int
    recovered: tuple[int, ...]  # one count per column, in COLUMN_NAMES order


COLUMNS = (
    Column("LCG public", draw_lcg_public, True),
    Column("LCG secret", draw_lcg_secret, False),
    *(
        Column(f"LFSR L={length}", partial(draw_lfsr, length), False)
        for length in LFSR_LENGTHS
    ),
)
COLUMN_NAMES = tuple(c.name for c in COLUMNS)


def recovered_from(stream: bytes, known_bytes: int, *, public_modulus: bool) -> bool:
    """Says whether the first `known_bytes` of `stream` give the next bytes.

    `stream` is a key's keystream from byte 0 and must be at least
    PREDICTED_BYTES longer than `known_bytes`.
    """
    # Eve gets nothing but the leading bytes, as under a known header.
    try:
        found = solve_known(stream[:known_bytes], 0, public_modulus=public_modulus).key
    except AttackError:
        # Fewer words than the rule needs: nothing is returned, so nothing
        # is recovered.
        return False
    if found is None:
        return False
    # Recovered means the rebuilt generator gives the 64 bytes that follow.
    end = known_bytes + PREDICTED_BYTES
    return keystream(found, known_bytes, PREDICTED_BYTES) == stream[known_bytes:end]


def recovery_table(
    byte_counts: Sequence[int], trials: int, entropy: Entropy
) -> tuple[RecoveryRow, ...]:
    """Counts, per known length and generator, the trials that were recovered."""
    counts = [[0] * len(COLUMNS) for _ in byte_counts]
    longest = max(byte_counts) + PREDICTED_BYTES
    for _ in range(trials):
        for column_index, column in enumerate(COLUMNS):
            # One fresh key per trial and column; one stream serves every k,
            # so a larger k only adds bytes to the same keystream.
            key = column.draw(entropy)
            stream = keystream(key, 0, longest)
            for row_index, known in enumerate(byte_counts):
                if recovered_from(stream, known, public_modulus=column.public_modulus):
                    counts[row_index][column_index] += 1
    return tuple(
        RecoveryRow(known, trials, tuple(row))
        for known, row in zip(byte_counts, counts, strict=True)
    )
