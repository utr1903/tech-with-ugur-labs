"""Step 4 of the lecture, `make disk` (first half): seal two disk images.

Run as the vault. The folder is packed into one archive, then each
sector is encrypted, once with a shift and once with a Vigenere key.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled
from app.keys.store import load_keys
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.archive import pack_folder
from app.vault.images import IMAGE_NAMES, write_image
from app.vault.sectors import seal


def register(subparsers: Subparsers) -> None:
    """Adds `app seal` to the parser."""
    subparsers.add_parser("seal", help="seal the sample folder").set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Packs the sample folder and writes both sealed images."""
    log.info("Sealing...", command=args.command)
    keys = load_keys(settings.keys_dir, log=log)
    # The archive is the plaintext m; its tar format is what step 4's
    # known-plaintext attack later relies on.
    archive = pack_folder(settings.sample_dir, log=log)
    # One image per disk cipher, both sealed from the same archive.
    sealed = {
        "shift": seal(archive, cipher="shift", key=(keys.disk_shift,)),
        "vigenere": seal(archive, cipher="vigenere", key=keys.disk_vigenere),
    }
    write_line(f"Sealed the sample folder ({len(archive)} bytes) into two images")
    for cipher, image in sealed.items():
        write_image(settings.disk_dir, cipher, image, log=log)
        labelled(IMAGE_NAMES[cipher], f"{len(image)} bytes, {cipher} cipher", width=20)
