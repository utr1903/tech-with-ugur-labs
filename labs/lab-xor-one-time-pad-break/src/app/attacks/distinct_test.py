"""Checks for dropping the sectors whose ciphertext repeats."""

from __future__ import annotations

import pytest

from app.attacks.distinct import distinct_sectors
from app.errors import AttackError
from app.vault.sectors import SECTOR, apply_repeat


def _sector(byte: int) -> bytes:
    """A sector filled with one byte value."""
    return bytes([byte]) * SECTOR


def test_every_copy_of_a_repeated_sector_is_dropped_in_order() -> None:
    # Property: a sector equal to another goes entirely; the rest keep their order.
    image = b"".join(_sector(b) for b in (1, 2, 1, 3, 2, 4))
    assert distinct_sectors(image) == (_sector(3), _sector(4))


def test_an_image_of_distinct_sectors_is_unchanged() -> None:
    # Property: nothing is dropped when nothing repeats.
    image = b"".join(_sector(b) for b in (5, 6, 7))
    assert distinct_sectors(image) == (_sector(5), _sector(6), _sector(7))


@pytest.mark.parametrize("image", [b"", bytes(SECTOR - 1)])
def test_an_empty_or_partial_image_is_an_attack_error(image: bytes) -> None:
    # Property: input the vault could not have written is refused plainly.
    with pytest.raises(AttackError):
        distinct_sectors(image)


def test_the_real_image_loses_its_zero_sectors(
    repeat_keys: dict[int, bytes], archive: bytes
) -> None:
    # Property: the zero padding is dropped, the prose stays.
    image = apply_repeat(archive, repeat_keys[12])
    kept = distinct_sectors(image)
    assert 0 < len(kept) < len(image) // SECTOR
    assert apply_repeat(bytes(SECTOR), repeat_keys[12]) not in kept
