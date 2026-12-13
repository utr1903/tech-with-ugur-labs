"""Steps 1, 4 and 5 of the lecture: which archive each disk image holds.

The otp and repeat images hold the sample folder packed as one archive.
The two snapshots hold that archive before and after one small note is
written over its end zeros. The vault seals these archives and the
verifier rebuilds them to judge Eve, so both read them from here.
"""

from __future__ import annotations

from pathlib import Path

from app.errors import VaultError
from app.logging_setup import Logger
from app.vault.archive import append_file, pack_folder

# The file added between the two snapshots.
ADDITION = "new-entry.txt"

# The images each target writes, in the order they are shown.
TARGET_IMAGES = {
    "otp": ("otp",),
    "snapshot": ("snapshot-1", "snapshot-2"),
    "repeat": ("repeat",),
}


def read_addition(addition_dir: Path) -> bytes:
    """Reads the note added before the second snapshot."""
    path = addition_dir / ADDITION
    # Without the note the second snapshot cannot be built.
    try:
        return path.read_bytes()
    except OSError as err:
        raise VaultError(f"{path} not found, the snapshot step needs it") from err


def archives(
    target: str, sample_dir: Path, addition_dir: Path, *, log: Logger
) -> dict[str, bytes]:
    """Packs the plaintext archive of every image `target` writes."""
    if target not in TARGET_IMAGES:
        raise VaultError(f"unknown disk target {target!r}")
    first = pack_folder(sample_dir, log=log)
    if target != "snapshot":
        return {TARGET_IMAGES[target][0]: first}
    # Snapshot 2 is snapshot 1 plus one file written over the end zeros,
    # so every earlier sector is the same in both.
    second = append_file(first, ADDITION, read_addition(addition_dir), log=log)
    return {"snapshot-1": first, "snapshot-2": second}
