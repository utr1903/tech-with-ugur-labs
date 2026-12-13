"""Steps 1, 4 and 5 of the lecture: what each disk target seals and under what.

`seal` and `open` share this plan so they cannot disagree: which key
seals each target and which files must come out again. Which archive
each image holds lives in `vault.contents`.
"""

from __future__ import annotations

import hashlib

from app.keys.store import load_pad
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.contents import ADDITION, TARGET_IMAGES, archives, read_addition
from app.vault.images import file_digests
from app.vault.sectors import apply_pad, apply_repeat

# The three things a reader can seal, one per lecture step.
TARGETS = ("otp", "snapshot", "repeat")

# The key file each target seals under; the snapshots share one pad.
_KEY_NAMES = {"otp": "otp-disk", "snapshot": "snapshot-disk", "repeat": "repeat-disk"}


def image_names(target: str) -> tuple[str, ...]:
    """Returns the image names `target` writes."""
    return TARGET_IMAGES[target]


def key_name(target: str) -> str:
    """Returns the name of the pad or key `target` seals under."""
    return _KEY_NAMES[target]


def plain_archives(target: str, settings: Settings, log: Logger) -> dict[str, bytes]:
    """Packs the plaintext archive of every image `target` writes."""
    return archives(target, settings.sample_dir, settings.sample_addition_dir, log=log)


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
        digests[ADDITION] = hashlib.sha256(
            read_addition(settings.sample_addition_dir)
        ).hexdigest()
    return digests
