"""Checks for the keystream policy."""

from __future__ import annotations

import pytest

from app.errors import CipherError
from app.generators.hashctr import HashKey, hash_bytes
from app.generators.lcg import LcgKey, lcg_bytes
from app.generators.lfsr import LfsrKey, lfsr_bytes
from app.keystream.generator import FAMILIES, GeneratorKey, Take, keystream, take_next

LCG = LcgKey(1664525, 1013904223, 2**32, 5)
LFSR = LfsrKey(16, (1 << 16) | (1 << 14) | (1 << 13) | (1 << 11) | 1, 0xACE1)
HASH = HashKey(bytes(range(32)))


def test_the_policy_names_the_four_families() -> None:
    # Property: the family names are the ones the steps use.
    assert FAMILIES == ("lcg", "lcg-secret", "lfsr", "control")


def test_keystream_dispatches_on_the_kind_of_key() -> None:
    # Property: each key type is served by its own generator.
    assert keystream(LCG, 3, 20) == lcg_bytes(LCG, 3, 20)
    assert keystream(LFSR, 3, 20) == lfsr_bytes(LFSR, 3, 20)
    assert keystream(HASH, 3, 20) == hash_bytes(HASH, 3, 20)


@pytest.mark.parametrize("key", [LCG, LFSR, HASH])
def test_a_negative_offset_or_length_is_refused(key: GeneratorKey) -> None:
    # Property: position only moves forward and lengths cannot be negative.
    with pytest.raises(CipherError):
        keystream(key, -1, 4)
    with pytest.raises(CipherError):
        keystream(key, 0, -1)


@pytest.mark.parametrize("key", [LCG, LFSR, HASH])
def test_take_next_hands_out_adjacent_bytes(key: GeneratorKey) -> None:
    # Property: two takes in a row neither overlap nor leave a gap.
    first = take_next(key, 0, 10)
    second = take_next(key, first.offset + len(first.key), 7)
    assert first == Take(0, keystream(key, 0, 10))
    assert second.offset == 10
    assert first.key + second.key == keystream(key, 0, 17)
