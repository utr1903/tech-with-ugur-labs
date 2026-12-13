"""Steps 1, 4 and 5 of the lecture: what each disk target seals and under what.

`seal` and `open` share this plan so they cannot disagree: which key
seals each target and which files must come out again. Which archive
each image holds lives in `vault.contents`.
"""

from __future__ import annotations

import hashlib

from app.keys.jsonfile import int_field, read_json, write_json_atomic
from app.keys.store import load_draw, load_pad
from app.logging_setup import Logger
from app.settings import Settings
from app.vault.contents import ADDITION, TARGET_IMAGES, archives, read_addition
from app.vault.images import file_digests
from app.vault.sectors import apply_pad, apply_repeat

# The three things a reader can seal, one per lecture step.
TARGETS = ("otp", "snapshot", "repeat")

# The record, kept beside the images, of which drawing of the pads
# sealed disk-otp.img. It holds a counter, nothing secret.
_OTP_RECORD = "otp-sealed.json"

# The key file each target seals under; the snapshots share one pad.
_KEY_NAMES = {"otp": "otp-disk", "snapshot": "snapshot-disk", "repeat": "repeat-disk"}


def image_names(target: str) -> tuple[str, ...]:
    """Returns the image names `target` writes."""
    return TARGET_IMAGES[target]


def key_name(target: str) -> str:
    """Returns the name of the pad or key `target` seals under."""
    return _KEY_NAMES[target]


def already_sealed(target: str, settings: Settings, *, log: Logger) -> bool:
    """Says whether the current one-time pad has already sealed its image."""
    # Only the one-time-pad image is guarded: the snapshots reuse their
    # pad and the short key repeats, both on purpose.
    if target != "otp":
        return False
    path = settings.disk_dir / _OTP_RECORD
    # No record means this disk volume was never sealed under a pad.
    if not path.is_file():
        return False
    try:
        log.info("Reading seal record...", path=str(path))
        # The record is written by `make otp`, so a broken one names that step.
        sealed_under = int_field(read_json(path, "otp"), "draw", path.name, "otp")
    except Exception:
        log.exception("Reading seal record failed.", path=str(path))
        raise
    else:
        log.info("Reading seal record succeeded.", path=str(path), draw=sealed_under)
    # `make keys` draws a new pad and a new number; only a match refuses.
    return sealed_under == load_draw(settings.keys_dir, log=log)


def record_sealed(target: str, settings: Settings, *, log: Logger) -> None:
    """Notes that the current one-time pad has now been used for its image."""
    if target != "otp":
        return
    path = settings.disk_dir / _OTP_RECORD
    draw = load_draw(settings.keys_dir, log=log)
    try:
        log.info("Writing seal record...", path=str(path), draw=draw)
        write_json_atomic(path, {"draw": draw})
    except Exception:
        log.exception("Writing seal record failed.", path=str(path), draw=draw)
        raise
    else:
        log.info("Writing seal record succeeded.", path=str(path))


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
