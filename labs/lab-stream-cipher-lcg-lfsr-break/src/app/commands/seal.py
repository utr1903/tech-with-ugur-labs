"""Steps 4 and 6 of the lecture, `make disk` and `make control` (first half):
seal the sample folder into disk images.

Run as the vault. The folder is packed into a tar archive and the whole
archive is XORed with ONE keystream that runs from offset 0 to the last
byte of the image.
"""

from __future__ import annotations

import argparse

from app.commands.disk_plan import (
    FAMILIES,
    TARGETS,
    already_sealed,
    record_sealed,
)
from app.commands.render import Subparsers, labelled
from app.keys.store import load_key
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.archive import pack_folder
from app.vault.images import IMAGE_KEYS, IMAGE_NAMES, write_image
from app.vault.sectors import SECTOR, apply_keystream

# How many bytes at each end of an image the reader sees.
_PREVIEW = 16


def register(subparsers: Subparsers) -> None:
    """Adds `app seal <disk|control>` to the parser."""
    parser = subparsers.add_parser("seal", help="seal the sample folder")
    parser.add_argument("target", choices=list(TARGETS))
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Packs the sample folder and writes the sealed image or images."""
    target: str = args.target
    log.info("Sealing...", target=target)
    # A keystream is used once: sealing again under the same keys would
    # put a second archive, if the folder changed, under the same bytes.
    if already_sealed(target, settings, log=log):
        write_line(
            "The image was already sealed under these keys; a keystream is "
            "used once, so draw new keys with `make keys` to seal again."
        )
        return
    # Every key is loaded before any image is written: a missing key then
    # stops the seal with nothing on disk, instead of leaving one image
    # written and no seal record.
    keys = {
        name: load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
        for name in TARGETS[target]
    }
    # The archive is the plaintext m; the key never leaves the store.
    archive = pack_folder(settings.sample_dir, log=log)
    for name, key in keys.items():
        # c = m XOR z, with z running from the first byte of the image.
        image = apply_keystream(archive, key)
        write_image(settings.disk_dir, name, image, log=log)
        write_line(f"Sealed the sample folder under the {FAMILIES[name]} keystream")
        # Sizes and previews only: the image is what Eve may read; the
        # key's numbers are never printed.
        labelled("image", IMAGE_NAMES[name], width=16)
        labelled(
            "archive",
            f"{len(image)} bytes, {len(image) // SECTOR} sectors",
            width=16,
        )
        labelled("first 16 bytes", image[:_PREVIEW].hex(), width=16)
        labelled("last 16 bytes", image[-_PREVIEW:].hex(), width=16)
    write_line(
        "A tar archive ends in zero bytes, so the last bytes of each image "
        "are keystream bytes themselves."
    )
    # Recorded after the images are written, so a seal that failed part
    # way has no record. Running it again is safe while the folder is
    # unchanged: the archive is the same bytes, so the same keystream
    # produces the same images.
    record_sealed(target, settings, log=log)
