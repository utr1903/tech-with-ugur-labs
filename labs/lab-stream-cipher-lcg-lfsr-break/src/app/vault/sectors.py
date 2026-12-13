"""Step 4 and 6 of the lecture: encrypting a whole disk image under one keystream.

A disk is read and written in fixed-size sectors, but the keystream does
not restart in each one: a single keystream runs from the first byte of
the image to the last, c = m XOR z, and opening the image is the same
call with the same keystream.
"""

from __future__ import annotations

from app.errors import VaultError
from app.keystream.generator import GeneratorKey, keystream
from app.xor.core import xor_bytes

# Bytes per sector: the unit a disk reads and writes.
SECTOR = 512


def apply_keystream(data: bytes, key: GeneratorKey) -> bytes:
    """XORs `data` with keystream bytes 0 .. len(data)-1 of `key`; its own inverse."""
    # A partial sector would make the last sector shorter than the
    # others; the vault only handles whole sectors.
    if len(data) % SECTOR != 0:
        raise VaultError(
            f"data must be a whole number of {SECTOR}-byte sectors, "
            f"got {len(data)} bytes"
        )
    # One keystream over the whole image, from offset 0 (never per sector):
    # c = m XOR z[0 : len(m)]. The same call turns c back into m.
    return xor_bytes(data, keystream(key, 0, len(data)))
