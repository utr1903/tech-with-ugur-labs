"""Checks for recovering the disk keys from the archive format."""

from __future__ import annotations

import random

import pytest

from app.attacks.disk_attack import break_disk_shift, break_disk_vigenere
from app.errors import AttackError
from app.vault.sectors import seal


def test_break_disk_shift_recovers_key_for_all_255_keys(archive: bytes) -> None:
    # Property: the last ciphertext byte is the key, confirmed by the magic.
    for k in range(1, 256):
        result = break_disk_shift(seal(archive, cipher="shift", key=(k,)))
        assert result.key == (k,)
        assert result.confirmed


def test_break_disk_vigenere_recovers_key_lengths_8_to_16(archive: bytes) -> None:
    # Property: key lengths that do not divide 512 are recovered as well.
    for length in range(8, 17):
        # Distinct bytes cannot repeat, so the key's own period is its length.
        key = tuple(random.Random(length).sample(range(256), length))
        result = break_disk_vigenere(seal(archive, cipher="vigenere", key=key))
        assert result.key == key
        assert result.confirmed


def test_disk_attacks_reject_empty_or_partial_image() -> None:
    # Property: only whole sectors are accepted, and the size is reported.
    for image in (b"", bytes(700)):
        for attack in (break_disk_shift, break_disk_vigenere):
            with pytest.raises(AttackError, match=str(len(image))):
                attack(image)


def test_wrong_format_is_reported_unconfirmed() -> None:
    # Property: random bytes are not a tar archive, so nothing is confirmed.
    image = random.Random(1).randbytes(2048)
    assert not break_disk_shift(image).confirmed
    assert not break_disk_vigenere(image).confirmed


def test_zero_final_byte_without_a_tar_archive_is_unconfirmed() -> None:
    # Property: key 0 is a valid shift key, so this is False, not an error.
    image = bytes([7]) * 511 + b"\x00"
    result = break_disk_shift(image)
    assert result.key == (0,)
    assert not result.confirmed


def test_all_zero_sector_gives_unconfirmed_period_one_key() -> None:
    # Property: a zero sector has period 1 and key (0,), without raising.
    result = break_disk_vigenere(bytes(512))
    assert result.key == (0,)
    assert not result.confirmed
