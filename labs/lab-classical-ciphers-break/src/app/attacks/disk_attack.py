"""Step 4 of the lecture: breaking the disk with known plaintext.

A tar archive ends in at least two blocks of zero bytes and begins with
a header holding the magic `ustar` plus a zero byte at offset 257.
Both are known plaintext, so no frequency guess and no key is ever
needed.

The attacks use the vault's public `unseal` and `SECTOR`: the image
format (512-byte sectors, one cipher per sector) is public knowledge,
not a secret (Kerckhoffs's principle); only the key is secret.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ciphers.periodicity import smallest_period
from app.errors import AttackError
from app.vault.sectors import SECTOR, unseal

# Where a ustar header holds its magic, and the magic itself.
MAGIC_OFFSET = 257
MAGIC = b"ustar\x00"


@dataclass(frozen=True)
class DiskResult:
    """The recovered key and whether the first sector then reads as tar."""

    key: tuple[int, ...]
    confirmed: bool


def _check_image(image: bytes) -> None:
    """Raises `AttackError` unless the image is whole sectors, at least one."""
    # The attacks read the first and the last sector of the image.
    if len(image) == 0 or len(image) % SECTOR != 0:
        raise AttackError(
            f"a disk image must be a whole number of {SECTOR}-byte sectors, "
            f"got {len(image)} bytes"
        )


def _confirm(image: bytes, cipher: str, key: tuple[int, ...]) -> bool:
    """Tells whether `key` turns the first sector into a tar header."""
    # Only a key that is right makes the magic appear at offset 257.
    first = unseal(image[:SECTOR], cipher=cipher, key=key)
    # first[257:263] == b"ustar\x00"
    return first[MAGIC_OFFSET : MAGIC_OFFSET + len(MAGIC)] == MAGIC


def break_disk_shift(image: bytes) -> DiskResult:
    """Recovers the disk shift key from the last byte of the image."""
    _check_image(image)
    # k = (c_i - m_i) mod 256, and the archive ends in zeros, so the
    # last plaintext byte is m_i = 0 and k = c_i: the last ciphertext
    # byte is the key.
    key = (image[-1],)
    return DiskResult(key, _confirm(image, "shift", key))


def break_disk_vigenere(image: bytes) -> DiskResult:
    """Recovers the disk Vigenere key from the last sector of the image."""
    _check_image(image)
    # The last sector is all zeros and the key restarts in every sector,
    # so k_{i mod L} = (c_i - 0) mod 256 = c_i: the sector is the key
    # repeated.
    last = image[-SECTOR:]
    # The repetition's smallest period is the key length L, so the first
    # L bytes are the key.
    key = tuple(last[: smallest_period(last)])
    return DiskResult(key, _confirm(image, "vigenere", key))
