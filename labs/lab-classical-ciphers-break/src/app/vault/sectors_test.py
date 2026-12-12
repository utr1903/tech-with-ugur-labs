"""Checks for sector-wise encryption of the disk image."""

from __future__ import annotations

import pytest

from app.errors import VaultError
from app.vault.sectors import SECTOR, seal, unseal

_DATA = bytes(range(256)) * 6
_KEYS = {"shift": (77,), "vigenere": (3, 250, 9, 41, 7)}


@pytest.mark.parametrize("cipher", ["shift", "vigenere"])
def test_seal_unseal_round_trip_both_ciphers(cipher: str) -> None:
    # Property: unsealing with the key gives back the exact bytes, same size.
    image = seal(_DATA, cipher=cipher, key=_KEYS[cipher])
    assert len(image) == len(_DATA)
    assert image != _DATA
    assert unseal(image, cipher=cipher, key=_KEYS[cipher]) == _DATA


def test_sector_restart() -> None:
    # Property: sealing sector 2 alone equals bytes 512..1023 of the image.
    key = _KEYS["vigenere"]
    image = seal(_DATA, cipher="vigenere", key=key)
    alone = seal(_DATA[SECTOR : 2 * SECTOR], cipher="vigenere", key=key)
    assert image[SECTOR : 2 * SECTOR] == alone


def test_unseal_rejects_partial_sector() -> None:
    # Property: a size that is not whole sectors is refused, naming it.
    with pytest.raises(VaultError, match="513"):
        unseal(bytes(513), cipher="shift", key=(1,))


def test_seal_rejects_unknown_cipher_and_bad_key() -> None:
    # Property: only shift and vigenere exist, and a shift has one symbol.
    with pytest.raises(VaultError):
        seal(bytes(SECTOR), cipher="rot13", key=(1,))
    with pytest.raises(VaultError):
        seal(bytes(SECTOR), cipher="shift", key=(1, 2))
    with pytest.raises(VaultError):
        seal(bytes(SECTOR), cipher="vigenere", key=())
