"""Checks for encrypting a whole image under one keystream."""

from __future__ import annotations

import pytest

from app.errors import VaultError
from app.generators.hashctr import HashKey
from app.keystream.generator import keystream
from app.vault.sectors import SECTOR, apply_keystream

_KEY = HashKey(secret=bytes(range(32)))


def test_apply_keystream_is_its_own_inverse() -> None:
    # Property: XOR under the same keystream twice returns the image.
    image = bytes(range(256)) * 4
    assert apply_keystream(apply_keystream(image, _KEY), _KEY) == image


def test_an_all_zero_image_becomes_the_keystream_from_offset_zero() -> None:
    # Property: c = m XOR z, so zeros give z[0 : len(m)] and the keystream
    # runs once over the whole image, never restarting per sector.
    image = bytes(2 * SECTOR)
    assert apply_keystream(image, _KEY) == keystream(_KEY, 0, 2 * SECTOR)


def test_partial_sector_is_refused() -> None:
    # Property: the vault only handles whole sectors.
    with pytest.raises(VaultError, match="512-byte sectors"):
        apply_keystream(bytes(SECTOR + 1), _KEY)
