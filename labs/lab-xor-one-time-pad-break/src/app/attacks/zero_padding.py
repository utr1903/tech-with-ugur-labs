"""Step 5 of the lecture, the repeating key: the key in the zero padding.

The last sector of a tar archive is zeros, and 0 XOR k = k, so under a
short key it is the key cycled. Its smallest period is the key length
and its first bytes are the key: no statistics are needed. The format
(sector size, where the archive ends) is public; the key is not.
"""

from __future__ import annotations

from app.attacks.distinct import whole_sectors
from app.vault.sectors import SECTOR
from app.xor.periodicity import smallest_period


def key_from_padding(image: bytes) -> bytes | None:
    """Reads the key from the image's last sector, or None if it shows none."""
    last = whole_sectors(image)[-1]
    # 0 XOR k_i = k_i: a padding sector is the key repeated from its start.
    period = smallest_period(last)
    # A period of more than half a sector repeats less than twice, so it
    # is not evidence of a short key (a pad used once ends in noise).
    if period > SECTOR // 2:
        return None
    return last[:period]
