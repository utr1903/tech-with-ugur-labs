"""Checks for packing bytes into bits and back."""

from __future__ import annotations

import random

import pytest

from app.arith.bits import from_bits, to_bits
from app.errors import CipherError


def test_to_bits_puts_the_most_significant_bit_of_byte_zero_first() -> None:
    # Property: 0x80 is 1 followed by seven zeros, 0x01 is seven zeros then 1.
    assert to_bits(b"\x80\x01") == (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1)


def test_bits_round_trip() -> None:
    # Property: from_bits(to_bits(x)) == x for any bytes.
    rng = random.Random(3)
    for n in range(0, 40):
        data = bytes(rng.randrange(256) for _ in range(n))
        assert from_bits(to_bits(data)) == data


def test_from_bits_needs_whole_bytes() -> None:
    # Property: a length that is not a multiple of 8 is refused.
    with pytest.raises(CipherError):
        from_bits((1, 0, 1))


def test_from_bits_refuses_a_value_that_is_not_a_bit() -> None:
    # Property: only 0 and 1 are bits.
    with pytest.raises(CipherError):
        from_bits((0, 0, 0, 0, 0, 0, 0, 2))
