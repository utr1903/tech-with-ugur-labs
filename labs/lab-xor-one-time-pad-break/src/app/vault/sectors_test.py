"""Checks for encrypting an image under a pad or a short key, sector by sector."""

from __future__ import annotations

import pytest

from app.errors import VaultError
from app.vault.sectors import SECTOR, apply_pad, apply_repeat, split_sectors

_PAD = bytes(range(256)) * 8
_KEY = b"\x11\x22\x33"


def test_apply_pad_is_its_own_inverse() -> None:
    # Property: XOR under the same pad twice returns the image.
    image = bytes(range(200)) * 5 + bytes(24)
    image = image[: 2 * SECTOR]
    assert apply_pad(apply_pad(image, _PAD), _PAD) == image


def test_apply_pad_xors_with_the_first_bytes_of_the_pad() -> None:
    # Property: c = m XOR pad[0 : len(m)]; an all-zero image gives the pad itself.
    assert apply_pad(bytes(SECTOR), _PAD) == _PAD[:SECTOR]


def test_apply_repeat_is_its_own_inverse() -> None:
    # Property: the repeating key also undoes itself.
    image = bytes(range(256)) * 4
    assert apply_repeat(apply_repeat(image, _KEY), _KEY) == image


def test_apply_repeat_gives_identical_sectors_identical_ciphertext() -> None:
    # Property: the key restarts in every sector, so equal sectors look equal.
    sector = bytes(range(256)) * 2
    out = apply_repeat(sector * 2, _KEY)
    assert out[:SECTOR] == out[SECTOR:]


def test_apply_repeat_of_zeros_returns_the_key_cycled() -> None:
    # Property: zero XOR k = k, so an empty sector shows the key repeating.
    out = apply_repeat(bytes(SECTOR), _KEY)
    assert out == (_KEY * SECTOR)[:SECTOR]


def test_partial_sector_is_refused_with_its_size() -> None:
    # Property: data that is not whole sectors names the byte count.
    with pytest.raises(VaultError, match="300 bytes"):
        apply_pad(bytes(300), _PAD)
    with pytest.raises(VaultError, match="300 bytes"):
        apply_repeat(bytes(300), _KEY)
    with pytest.raises(VaultError, match="300 bytes"):
        split_sectors(bytes(300))


def test_pad_shorter_than_the_image_is_refused_with_both_sizes() -> None:
    # Property: a short pad is an error that says how short, never a short key.
    with pytest.raises(VaultError, match=r"pad has 100 bytes .* 512 bytes"):
        apply_pad(bytes(SECTOR), bytes(100))


def test_empty_key_is_refused() -> None:
    # Property: an empty key cannot be repeated.
    with pytest.raises(VaultError, match="empty"):
        apply_repeat(bytes(SECTOR), b"")


def test_split_sectors_cuts_whole_sectors_in_order() -> None:
    # Property: sectors are 512 bytes each and join back into the image.
    image = bytes(range(256)) * 6
    parts = split_sectors(image)
    assert len(parts) == 3 and all(len(p) == SECTOR for p in parts)
    assert b"".join(parts) == image


def test_split_sectors_refuses_an_empty_image() -> None:
    # Property: an empty image has no sectors and is an error.
    with pytest.raises(VaultError, match="empty"):
        split_sectors(b"")
