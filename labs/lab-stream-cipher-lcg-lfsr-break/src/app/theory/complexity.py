"""Lecture step: the 2L rule of Berlekamp-Massey and the complexity of random bits.

Given 2L bits of a register of length L, Berlekamp-Massey returns that
register; given fewer it may return one that predicts wrongly. Random
bits have a linear complexity close to half their length.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from functools import cache

from app.arith.berlekamp_massey import Register, berlekamp_massey, complexity_profile
from app.arith.bits import to_bits
from app.arith.gf2 import is_irreducible
from app.errors import CipherError
from app.generators.lfsr import LfsrKey, lfsr_bits


@dataclass(frozen=True)
class Threshold:
    """How often the register found from 2L - missing bits mispredicts."""

    length: int  # L
    missing: int  # bits short of 2L
    trials: int
    wrong: int  # trials whose register gets the next bit wrong


def expected_complexity(bits: int) -> Fraction:
    """Returns the mean linear complexity of all strings of `bits` bits.

    n/2 + (4 + n mod 2)/18 - 2^-n (n/3 + 2/9), with n the number of bits.
    """
    n = bits
    return (
        Fraction(n, 2)
        + Fraction(4 + n % 2, 18)
        - Fraction(1, 2**n) * (Fraction(n, 3) + Fraction(2, 9))
    )


def _draw_key(rng: random.Random, length: int) -> LfsrKey:
    """Draws irreducible taps of degree `length` and a non-zero state."""
    # An irreducible T(X) makes the shortest register exactly L for any
    # non-zero state, so the 2L rule has a clean answer to compare with.
    while True:
        polynomial = (1 << length) | (rng.getrandbits(length - 1) << 1) | 1
        if is_irreducible(polynomial):
            return LfsrKey(length, polynomial, rng.randrange(1, 1 << length))


@cache
def _draw_keys(length: int, trials: int, seed: int) -> tuple[LfsrKey, ...]:
    """Draws `trials` keys from `seed`; the same arguments give the same keys."""
    # Testing irreducibility is the slow part, and every column of the
    # table uses the same registers, so they are drawn once and reused.
    rng = random.Random(seed)
    return tuple(_draw_key(rng, length) for _ in range(trials))


def _predict_next(register: Register, bits: tuple[int, ...]) -> int:
    """Returns sigma_n = XOR_{j=1..Lambda} tau_j * sigma_{n-j} for n = len(bits)."""
    n = len(bits)
    value = 0
    for j in range(1, register.length + 1):
        value ^= ((register.polynomial >> j) & 1) & bits[n - j]
    return value


def below_threshold(length: int, missing: int, trials: int, seed: int) -> Threshold:
    """Counts trials where the register from 2L - missing bits misses the next bit."""
    known = 2 * length - missing
    if known < 1:
        raise CipherError(f"{missing} missing bits leave nothing of 2*{length}")
    wrong = 0
    for key in _draw_keys(length, trials, seed):
        # The bit after the known ones is the one the register must predict.
        stream = lfsr_bits(key, 0, known + 1)
        register = berlekamp_massey(stream[:known])
        wrong += _predict_next(register, stream[:known]) != stream[known]
    return Threshold(length, missing, trials, wrong)


def settles_at_2l(length: int, trials: int, seed: int) -> bool:
    """Says whether Lambda is L at 2L bits and still L at 4L bits, every trial."""
    for key in _draw_keys(length, trials, seed):
        profile = complexity_profile(lfsr_bits(key, 0, 4 * length))
        # Lambda never decreases, so equal at both ends means constant between.
        if profile[2 * length - 1] != length or profile[4 * length - 1] != length:
            return False
    return True


def mean_random_complexity(
    bits: int, trials: int, entropy: Callable[[int], bytes]
) -> float:
    """Returns the mean Lambda of `trials` strings of `bits` bits from `entropy`."""
    total = 0
    for _ in range(trials):
        # Whole bytes from the source, cut to exactly `bits` bits.
        stream = to_bits(entropy((bits + 7) // 8))[:bits]
        total += berlekamp_massey(stream).length
    return total / trials
