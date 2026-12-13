"""Steps 1, 4 and 5 of the lecture, `make otp`, `make snapshot` and
`make disk` (first half): seal the sample folder into disk images.

Run as the vault. The folder is packed into a tar archive and the
archive is XORed sector by sector: under a pad as long as itself, as
two snapshots under one pad, or under a short repeating key.
"""

from __future__ import annotations

import argparse

from app.commands.disk_plan import TARGETS, key_name, plain_archives, transform
from app.commands.render import Subparsers, labelled
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.images import IMAGE_NAMES, write_image
from app.vault.sectors import SECTOR


def register(subparsers: Subparsers) -> None:
    """Adds `app seal <otp|snapshot|repeat>` to the parser."""
    parser = subparsers.add_parser("seal", help="seal the sample folder")
    parser.add_argument("target", choices=TARGETS)
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Packs the sample folder and writes the sealed image or images."""
    target: str = args.target
    log.info("Sealing...", target=target)
    # The archives are the plaintexts m; the key never leaves the store.
    plain = plain_archives(target, settings, log)
    sealed = {
        name: transform(target, archive, settings, log)
        for name, archive in plain.items()
    }
    write_line(f"Sealed the sample folder under key {key_name(target)}")
    for name, image in sealed.items():
        write_image(settings.disk_dir, name, image, log=log)
        # Sizes only: the image's bytes are what Eve may read, the key's never.
        labelled(
            IMAGE_NAMES[name],
            f"{len(image)} bytes, {len(image) // SECTOR} sectors",
            width=22,
        )
