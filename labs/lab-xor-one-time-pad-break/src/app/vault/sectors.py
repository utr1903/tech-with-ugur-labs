"""Steps 1, 4 and 5 of the lecture: encrypting an image sector by sector.

A disk is read and written in fixed-size sectors. Under a pad the whole
image is XORed with the pad's first bytes; under a short key every
sector is XORed with the key cycled from its own first byte, so a
sector can be opened on its own.
"""

from __future__ import annotations

from app.errors import VaultError
from app.xor.core import xor_bytes, xor_cycle

# Bytes per sector: the unit a disk reads and writes.
SECTOR = 512


def _check_whole_sectors(data: bytes) -> None:
    """Raises `VaultError` unless `data` is a whole number of sectors."""
    # A partial sector would make the last sector shorter than the
    # others; the vault only handles whole sectors.
    if len(data) % SECTOR != 0:
        raise VaultError(
            f"data must be a whole number of {SECTOR}-byte sectors, "
            f"got {len(data)} bytes"
        )


def apply_pad(data: bytes, pad: bytes) -> bytes:
    """XORs `data` with the first len(data) bytes of `pad`; its own inverse."""
    _check_whole_sectors(data)
    # A pad shorter than the image would silently leave the tail
    # unencrypted, or force a byte to be used twice: refuse instead.
    if len(pad) < len(data):
        raise VaultError(
            f"the pad has {len(pad)} bytes but the image needs {len(data)} bytes"
        )
    # c = m XOR pad[0 : len(m)]; the same call turns c back into m.
    return xor_bytes(data, pad[: len(data)])


def apply_repeat(data: bytes, key: bytes) -> bytes:
    """XORs every sector with `key` cycled from position 0; its own inverse."""
    _check_whole_sectors(data)
    if not key:
        raise VaultError("the disk key is empty, so it cannot be repeated")
    out = bytearray()
    for start in range(0, len(data), SECTOR):
        # Each sector is a message of its own, so the key restarts at
        # position 0: c_i = m_i XOR k_(i mod L), i counted within the sector.
        out += xor_cycle(data[start : start + SECTOR], key)
    return bytes(out)


def split_sectors(image: bytes) -> tuple[bytes, ...]:
    """Cuts `image` into its 512-byte sectors, in order."""
    # An empty image has no sector to look at, and attacks on it would
    # silently report nothing.
    if not image:
        raise VaultError("the image is empty")
    _check_whole_sectors(image)
    return tuple(image[i : i + SECTOR] for i in range(0, len(image), SECTOR))
