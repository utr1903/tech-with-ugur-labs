"""Checks for XOR of byte strings."""

from __future__ import annotations

import random

import pytest

from app.errors import CipherError
from app.xor.core import xor_bytes


def _rand(rng: random.Random, n: int) -> bytes:
    """Draws n pseudo-random bytes for a reproducible property check."""
    return bytes(rng.randrange(256) for _ in range(n))


def test_xor_obeys_the_group_laws() -> None:
    # Property: XOR is associative, commutative, has zero as neutral and
    # is its own inverse, so (m ^ k) ^ k == m.
    rng = random.Random(1)
    for _ in range(50):
        a, b, c = (_rand(rng, 33) for _ in range(3))
        zero = bytes(33)
        assert xor_bytes(xor_bytes(a, b), c) == xor_bytes(a, xor_bytes(b, c))
        assert xor_bytes(a, b) == xor_bytes(b, a)
        assert xor_bytes(a, zero) == a
        assert xor_bytes(a, a) == zero
        assert xor_bytes(xor_bytes(a, b), b) == a


def test_xor_matches_big_integer_xor() -> None:
    # Property: byte-wise XOR equals XOR of the two numbers they spell.
    rng = random.Random(2)
    a, b = _rand(rng, 40), _rand(rng, 40)
    expected = (int.from_bytes(a) ^ int.from_bytes(b)).to_bytes(len(a))
    assert xor_bytes(a, b) == expected


def test_cryptopals_fixed_xor_vector() -> None:
    # Property: the published fixed-XOR example comes out as printed.
    a = bytes.fromhex("1c0111001f010100061a024b53535009181c")
    b = bytes.fromhex("686974207468652062756c6c277320657965")
    assert xor_bytes(a, b) == bytes.fromhex("746865206b696420646f6e277420706c6179")


def test_unequal_lengths_are_refused() -> None:
    # Property: bytes without a partner are an error, not silently dropped.
    with pytest.raises(CipherError):
        xor_bytes(b"ab", b"a")


def test_key_reuse_worked_example() -> None:
    # Property: under one keystream, c_1 XOR c_2 = m_1 XOR m_2 for these bytes.
    keystream = bytes.fromhex("3c5a119907")
    c1, c2 = xor_bytes(b"we go", keystream), xor_bytes(b"no it", keystream)
    assert c1 == bytes.fromhex("4b3f31fe68")
    assert c2 == bytes.fromhex("523531f073")
    assert xor_bytes(c1, c2) == xor_bytes(b"we go", b"no it")
    assert xor_bytes(c1, c2) == bytes.fromhex("190a000e1b")


def test_malleability_worked_example() -> None:
    # Property: D_k(c XOR delta) = m XOR delta turns PAY 100 into
    # PAY 900 without the keystream.
    keystream = b"\xa7" * 7
    c = xor_bytes(b"PAY 100", keystream)
    assert c[4] == 0x96
    delta = bytes([0, 0, 0, 0, 0x08, 0, 0])
    assert xor_bytes(xor_bytes(c, delta), keystream) == b"PAY 900"


def test_zero_plaintext_worked_example() -> None:
    # Property: 0 XOR k = k, so zeros print the key.
    key = bytes.fromhex("a6b85c")
    assert xor_bytes(bytes(3), key) == key
