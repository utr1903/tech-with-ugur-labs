"""Step 4 of the lecture, the first shortcut on the disk: two snapshots, one pad.

Both snapshots were sealed under the same pad, so XORing the images
cancels it: c_1 XOR c_2 = m_1 XOR m_2. Where the first snapshot held
zero padding, m_1 = 0 and the XOR is the new plaintext itself, tar
header included. The header is read by hand from fixed offsets of the
public format; no archive reader is needed, and none is trusted with
attacker-side data.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.attacks.distinct import whole_sectors
from app.errors import AttackError
from app.vault.sectors import SECTOR
from app.xor.core import xor_bytes

# Where the fields sit in a tar header sector (ustar format).
_NAME = slice(0, 100)
_SIZE = slice(124, 136)
_MAGIC = slice(257, 262)


@dataclass(frozen=True)
class SnapshotFinding:
    """The sectors that changed and the file written into them."""

    changed_sectors: tuple[int, ...]
    name: str
    content: bytes


def _parse_size(field: bytes) -> int:
    """Reads the octal size field, which ends at its first NUL or space."""
    text = field.split(b"\0")[0].strip(b" ")
    # Octal digits only: anything else is not a size the format allows.
    if not text or any(b not in b"01234567" for b in text):
        raise AttackError("the header's size field is not an octal number")
    return int(text, 8)


def _read_header(header: bytes) -> tuple[str, int]:
    """Returns the file name and size written in a header sector."""
    # The magic is what tells a header from a changed prose sector.
    if header[_MAGIC] != b"ustar":
        raise AttackError("the first changed sector holds no readable tar header")
    raw_name = header[_NAME].split(b"\0")[0]
    try:
        name = raw_name.decode("utf-8")
    except UnicodeDecodeError as err:
        raise AttackError("the header's file name is not text") from err
    if not name:
        raise AttackError("the header holds no file name")
    return name, _parse_size(header[_SIZE])


def diff_snapshots(first: bytes, second: bytes) -> SnapshotFinding:
    """Lists the changed sectors and reads the added file out of the XOR."""
    whole_sectors(first)
    whole_sectors(second)
    # Only the common length can be compared; a longer tail has no partner.
    common = min(len(first), len(second))
    # c_1 XOR c_2 = m_1 XOR m_2, and m_1 = 0 in the old padding
    delta = xor_bytes(first[:common], second[:common])
    changed = tuple(
        i for i in range(common // SECTOR) if any(delta[i * SECTOR : (i + 1) * SECTOR])
    )
    if not changed:
        raise AttackError("the two snapshots are identical, nothing was added")
    start = changed[0] * SECTOR
    name, size = _read_header(delta[start : start + SECTOR])
    # The content follows the header sector directly.
    end = start + SECTOR + size
    if end > common:
        raise AttackError("the header's size runs past the end of the image")
    return SnapshotFinding(changed, name, delta[start + SECTOR : end])
