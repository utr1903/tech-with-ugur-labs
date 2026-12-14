"""Checks for the hash-counter keystream."""

from __future__ import annotations

from hashlib import sha256

import pytest

from app.errors import CipherError
from app.generators.hashctr import BLOCK_BYTES, HashKey, hash_bytes

KEY = HashKey(bytes(range(32)))


def test_block_zero_is_the_hash_of_the_secret_and_a_zero_counter() -> None:
    # Property: block j is SHA-256(secret || j as 8 bytes, big-endian).
    assert hash_bytes(KEY, 0, 32) == sha256(KEY.secret + bytes(8)).digest()
    block_two = sha256(KEY.secret + (2).to_bytes(8, "big")).digest()
    assert hash_bytes(KEY, 2 * BLOCK_BYTES, 32) == block_two


def test_any_slice_equals_the_slice_of_the_whole_stream() -> None:
    # Property: slices that cross block boundaries match the whole stream.
    whole = hash_bytes(KEY, 0, 200)
    for offset in (0, 1, 31, 32, 33, 63, 100):
        for length in (0, 1, 2, 32, 65):
            assert hash_bytes(KEY, offset, length) == whole[offset : offset + length]


def test_a_secret_of_the_wrong_size_is_refused() -> None:
    # Property: the secret is exactly 32 bytes.
    with pytest.raises(CipherError):
        HashKey(bytes(31))
