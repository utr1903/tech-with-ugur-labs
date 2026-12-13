"""Step 5 of the lecture, the repeating key: drop the repeated sectors.

Under a short key that restarts in every sector, all-zero plaintext
sectors all seal to the same ciphertext. Left in, they would show the
key length for free (distance exactly 0), so the statistical route
works without them; the zero-padding route reads exactly what is
dropped here. The sector size is public knowledge of the image format,
like the image names: the format is public, the key is not.
"""

from __future__ import annotations

from collections import Counter

from app.errors import AttackError, VaultError
from app.vault.sectors import split_sectors


def whole_sectors(image: bytes) -> tuple[bytes, ...]:
    """Cuts `image` into sectors, turning a bad image into `AttackError`."""
    # The vault refuses empty and partial images; for Eve that is bad
    # input to an attack, so say it in the attacks' own words.
    try:
        return split_sectors(image)
    except VaultError as err:
        raise AttackError(f"cannot attack this image: {err}") from err


def distinct_sectors(image: bytes) -> tuple[bytes, ...]:
    """Returns the sectors whose ciphertext occurs once, in image order."""
    sectors = whole_sectors(image)
    # Equal ciphertext means equal plaintext under one key (the key
    # restarts per sector); every copy goes, not all but one, so the
    # kept sectors share no ciphertext with any other.
    counts = Counter(sectors)
    # Archive header sectors are not repeats (each holds its own file name
    # and size), so they stay. They are mostly zeros, so they show key
    # bytes; that is still plain statistics on the ciphertext.
    return tuple(s for s in sectors if counts[s] == 1)
