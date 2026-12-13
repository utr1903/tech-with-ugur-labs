"""Steps 1, 4 and 5 of the lecture: what each disk target seals and under what.

`seal` and `open` share this plan so they cannot disagree: which images
a target makes, which archive goes into each, which key seals it and
which files must come out again.
"""

from __future__ import annotations

import hashlib

from app.errors import VaultError
from app.keys.store import load_pad
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.archive import append_file, pack_folder
from app.vault.images import file_digests
from app.vault.sectors import apply_pad, apply_repeat

# The three things a reader can seal, one per lecture step.
TARGETS = ("otp", "snapshot", "repeat")

# The key file each target seals under; the snapshots share one pad.
_KEY_NAMES = {"otp": "otp-disk", "snapshot": "snapshot-disk", "repeat": "repeat-disk"}

# The image names a target writes, in the order they are shown.
_IMAGES = {
    "otp": ("otp",),
    "snapshot": ("snapshot-1", "snapshot-2"),
    "repeat": ("repeat",),
}

# The file added between the two snapshots.
ADDITION = "new-entry.txt"


def image_names(target: str) -> tuple[str, ...]:
    """Returns the image names `target` writes."""
    return _IMAGES[target]


def key_name(target: str) -> str:
    """Returns the name of the pad or key `target` seals under."""
    return _KEY_NAMES[target]


def _read_addition(settings: Settings) -> bytes:
    """Reads the file added before the second snapshot."""
    path = settings.sample_addition_dir / ADDITION
    if not path.is_file():
        raise VaultError(f"{path} not found, the snapshot step needs it")
    return path.read_bytes()


def archives(target: str, settings: Settings, log: Logger) -> dict[str, bytes]:
    """Packs the plaintext archive of every image `target` writes."""
    first = pack_folder(settings.sample_dir, log=log)
    if target != "snapshot":
        return {_IMAGES[target][0]: first}
    # Snapshot 2 is snapshot 1 plus one file written over the end zeros,
    # so every earlier sector is the same in both.
    second = append_file(first, ADDITION, _read_addition(settings), log=log)
    return {"snapshot-1": first, "snapshot-2": second}


def transform(target: str, data: bytes, settings: Settings, log: Logger) -> bytes:
    """Seals or opens `data` under the key of `target`; XOR is its own inverse."""
    key = load_pad(key_name(target), settings.keys_dir, log=log)
    # Under the short key every sector restarts the key; under a pad the
    # whole image takes the pad's first bytes.
    if target == "repeat":
        return apply_repeat(data, key)
    return apply_pad(data, key)


def expected_digests(name: str, settings: Settings) -> dict[str, str]:
    """Returns the SHA-256 every file of image `name` must have once opened."""
    digests = file_digests(settings.sample_dir)
    # The second snapshot also holds the added file.
    if name == "snapshot-2":
        digests[ADDITION] = hashlib.sha256(_read_addition(settings)).hexdigest()
    return digests
