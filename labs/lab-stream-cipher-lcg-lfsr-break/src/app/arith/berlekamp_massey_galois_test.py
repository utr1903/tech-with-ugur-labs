"""Cross-check of Berlekamp-Massey against the galois package (tests only)."""

from __future__ import annotations

import random

import galois

from app.arith.berlekamp_massey import berlekamp_massey

GF2 = galois.GF(2)
BIT_COUNT = 256


def _reverse(poly: int, width: int) -> int:
    """Returns `poly` with its `width` low bits in the opposite order."""
    return int(format(poly, f"0{width}b")[::-1], 2)


def _lfsr_bits(rng: random.Random, count: int) -> list[int]:
    """Returns `count` bits of a random register of length 2..100."""
    length = rng.randrange(2, 101)
    # Bit 0 and bit `length` of T(X) are set, the taps between are random.
    polynomial = (1 << length) | rng.getrandbits(length - 1) << 1 | 1
    taps = polynomial >> 1
    window = rng.getrandbits(length) or 1
    mask = (1 << length) - 1
    bits = [(window >> (length - 1 - r)) & 1 for r in range(length)]
    # sigma_{i+L} = XOR_j tau_j sigma_{i+L-j}, with the newest bit lowest.
    while len(bits) < count:
        bit = (window & taps).bit_count() & 1
        bits.append(bit)
        window = ((window << 1) | bit) & mask
    return bits[:count]


def _agrees_with_galois(bits: list[int]) -> None:
    """Asserts same length, and same polynomial where it is unique."""
    ours = berlekamp_massey(bits)
    theirs = galois.berlekamp_massey(GF2(bits))
    # galois returns the characteristic polynomial, degree Lambda: it is
    # X^Lambda * T(1/X), this lab's connection polynomial reversed.
    assert theirs.degree == ours.length
    # Only when 2*Lambda <= n is the shortest register unique.
    if 2 * ours.length <= len(bits):
        assert _reverse(int(theirs), ours.length + 1) == ours.polynomial


def test_agrees_with_galois_on_random_strings() -> None:
    # Property: on 100 random 256-bit strings both give the same register.
    rng = random.Random(21)
    for _ in range(100):
        _agrees_with_galois([rng.randrange(2) for _ in range(BIT_COUNT)])


def test_agrees_with_galois_on_register_output() -> None:
    # Property: on 100 strings from random registers both give the same one.
    rng = random.Random(22)
    for _ in range(100):
        _agrees_with_galois(_lfsr_bits(rng, BIT_COUNT))
