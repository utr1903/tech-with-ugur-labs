"""Checks for bit weight and Hamming distance."""

from __future__ import annotations

import pytest

from app.errors import CipherError
from app.xor.hamming import hamming, weight


def test_weight_counts_set_bits() -> None:
    # Property: wt(0x00) = 0, wt(0xFF) = 8, wt(0xFF 0x05) = 10.
    assert weight(b"\x00") == 0
    assert weight(b"\xff") == 8
    assert weight(b"\xff\x05") == 10


def test_cryptopals_hamming_vector() -> None:
    # Property: the published example distance is 37.
    assert hamming(b"this is a test", b"wokka wokka!!!") == 37


def test_hamming_of_equal_strings_is_zero() -> None:
    # Property: d_H(u, u) = 0 and d_H is symmetric.
    assert hamming(b"abc", b"abc") == 0
    assert hamming(b"abc", b"abd") == hamming(b"abd", b"abc")


def test_unequal_lengths_are_refused() -> None:
    # Property: distance is only defined between equal lengths.
    with pytest.raises(CipherError):
        hamming(b"a", b"ab")
