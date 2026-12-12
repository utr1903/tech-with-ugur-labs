"""Step 4 of the lecture: encrypting an image sector by sector.

A disk is read and written in fixed-size sectors, so each sector is
encrypted on its own and no sector depends on another.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.ciphers import shift, vigenere
from app.ciphers.alphabet import BYTES
from app.errors import VaultError

# Bytes per sector: the unit a disk reads and writes.
SECTOR = 512

_CIPHERS = ("shift", "vigenere")


def _check(data: bytes, cipher: str, key: Sequence[int]) -> None:
    """Raises `VaultError` for an unknown cipher, bad key or partial sector."""
    # Only the two byte ciphers of the lecture exist on the disk.
    if cipher not in _CIPHERS:
        raise VaultError(f"unknown disk cipher {cipher!r}, use one of {_CIPHERS}")
    # A shift has exactly one key symbol; a Vigenere key needs at least one.
    if len(key) == 0 or (cipher == "shift" and len(key) != 1):
        raise VaultError(f"a {cipher} disk key has the wrong length {len(key)}")
    # A partial sector would make the last sector shorter than the
    # others; the vault only handles whole sectors.
    if len(data) % SECTOR != 0:
        raise VaultError(
            f"data must be a whole number of {SECTOR}-byte sectors, "
            f"got {len(data)} bytes"
        )


def _apply(data: bytes, cipher: str, key: Sequence[int], *, forward: bool) -> bytes:
    """Runs the cipher over every sector, each from key position 0."""
    # Validate first so a bad key never yields a wrong image.
    _check(data, cipher, key)
    out = bytearray()
    for start in range(0, len(data), SECTOR):
        sector = data[start : start + SECTOR]
        # Each sector is a message of its own, so the key restarts at
        # position 0 in every sector: i is the index within the sector.
        if cipher == "shift":
            # c_i = (m_i + k) mod 256, or m_i = (c_i - k) mod 256
            step = shift.encrypt if forward else shift.decrypt
            out += bytes(step(sector, key[0], BYTES))
        else:
            # c_i = (m_i + k_{i mod L}) mod 256, or the inverse
            vstep = vigenere.encrypt if forward else vigenere.decrypt
            out += bytes(vstep(sector, key, BYTES))
    return bytes(out)


def seal(data: bytes, *, cipher: str, key: Sequence[int]) -> bytes:
    """Encrypts `data` sector by sector; the result has the same size."""
    # Nothing is appended: the image is exactly as long as the archive.
    return _apply(data, cipher, key, forward=True)


def unseal(image: bytes, *, cipher: str, key: Sequence[int]) -> bytes:
    """Decrypts a sealed image back to the original bytes."""
    return _apply(image, cipher, key, forward=False)
