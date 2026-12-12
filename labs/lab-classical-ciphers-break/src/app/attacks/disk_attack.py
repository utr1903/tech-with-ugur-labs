"""Breaking the encrypted disk with what the archive format guarantees.

A tar archive ends in at least two blocks of zero bytes and begins with
a header holding the magic `ustar` plus a zero byte at offset 257.
Both are known plaintext, so no frequency guess and no key is ever
needed.
"""

from __future__ import annotations

from dataclasses import dataclass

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


def smallest_period(block: bytes) -> int:
    """Returns the smallest p >= 1 with block[i] == block[i - p] for i >= p."""
    # A period of an empty block is meaningless.
    if len(block) == 0:
        raise AttackError("an empty block has no period")
    # Shifting the block by p must line it up with itself; a trailing
    # partial repetition is allowed. p = len(block) always works, so the
    # search ends.
    return next(p for p in range(1, len(block) + 1) if block[p:] == block[:-p])


def _check_image(image: bytes) -> None:
    """Raises `AttackError` unless the image is whole sectors, at least one."""
    # The attacks read the first and the last sector of the image.
    if len(image) == 0 or len(image) % SECTOR != 0:
        raise AttackError(
            f"a disk image is a whole number of {SECTOR}-byte sectors, "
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
    # The archive ends in zeros, so the last plaintext byte is 0 and
    # c = (0 + k) mod 256 = k: the last ciphertext byte is the key.
    key = (image[-1],)
    return DiskResult(key, _confirm(image, "shift", key))


def break_disk_vigenere(image: bytes) -> DiskResult:
    """Recovers the disk Vigenere key from the last sector of the image."""
    _check_image(image)
    # The last sector is all zeros and the key restarts in every sector,
    # so c_i = (0 + k_{i mod L}) mod 256: the sector is the key repeated.
    last = image[-SECTOR:]
    # The repetition's smallest period is the key length L, so the first
    # L bytes are the key.
    key = tuple(last[: smallest_period(last)])
    return DiskResult(key, _confirm(image, "vigenere", key))
