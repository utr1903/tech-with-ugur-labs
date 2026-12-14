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

from app.arith.bits import to_bits
from app.attacks.known import whole_words
from app.attacks.known_solve import public_fit
from app.attacks.lcg_solve import recover_modulus, rewind_lcg, solve_parameters
from app.attacks.lfsr_solve import fit_register, rewind_lfsr
from app.errors import AttackError, ReportError
from app.keys.draw import (
    Entropy,
    draw_lcg_public,
    draw_lcg_secret,
    draw_lfsr,
)
from app.keystream.generator import GeneratorKey, keystream
from app.tuning import LFSR_LENGTHS, MIN_PUBLIC_WORDS, PREDICTED_BYTES


@dataclass(frozen=True)
class Column:
    """One generator of the table: how a key is drawn and which rule Eve uses."""

    name: str
    draw: Callable[[Entropy], GeneratorKey]
    rule: str  # the solver of its scene: "public", "secret" or "lfsr"


@dataclass(frozen=True)
class RecoveryRow:
    """How many trials were recovered from `known_bytes` known keystream bytes."""

    known_bytes: int
    trials: int
    recovered: tuple[int, ...]  # one count per column, in COLUMN_NAMES order


COLUMNS = (
    Column("LCG public", draw_lcg_public, "public"),
    Column("LCG secret", draw_lcg_secret, "secret"),
    *(
        Column(f"LFSR L={length}", partial(draw_lfsr, length), "lfsr")
        for length in LFSR_LENGTHS
    ),
)
COLUMN_NAMES = tuple(c.name for c in COLUMNS)


def _solve(known: bytes, rule: str) -> GeneratorKey | None:
    """Runs the solver of the column's scene on keystream known from byte 0."""
    # Steps 3 and 4: Berlekamp-Massey alone, on the known bits.
    if rule == "lfsr":
        bits = to_bits(known)
        fit = fit_register(bits)
        return rewind_lfsr(fit.register, bits, 0) if fit.accepted else None
    first, words = whole_words(known, 0)
    # Step 1: three whole words give alpha, and the rest must agree.
    if rule == "public":
        if len(words) < MIN_PUBLIC_WORDS:
            return None
        solution = public_fit(words).accepted
    # Step 2: mu from the gcd of the terms, then the congruence modulo mu.
    else:
        mu = recover_modulus(words).modulus
        solution = None if mu is None else solve_parameters(words, mu)
    return None if solution is None else rewind_lcg(solution, words[0], first)


def recovered_from(stream: bytes, known_bytes: int, *, rule: str) -> bool:
    """Says whether the first `known_bytes` of `stream` give the next bytes.

    `stream` is a key's keystream from byte 0 and must be at least
    PREDICTED_BYTES longer than `known_bytes`.
    """
    # Eve gets nothing but the leading bytes, as under a known header.
    try:
        found = _solve(stream[:known_bytes], rule)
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
    # max() of nothing would fail with a message about sequences.
    if not byte_counts:
        raise ReportError("the table needs at least one known byte count")
    counts = [[0] * len(COLUMNS) for _ in byte_counts]
    longest = max(byte_counts) + PREDICTED_BYTES
    for _ in range(trials):
        for column_index, column in enumerate(COLUMNS):
            # One fresh key per trial and column; one stream serves every k,
            # so a larger k only adds bytes to the same keystream.
            key = column.draw(entropy)
            stream = keystream(key, 0, longest)
            for row_index, known in enumerate(byte_counts):
                if recovered_from(stream, known, rule=column.rule):
                    counts[row_index][column_index] += 1
    return tuple(
        RecoveryRow(known, trials, tuple(row))
        for known, row in zip(byte_counts, counts, strict=True)
    )
