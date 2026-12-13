"""Step 4 of the lecture, `make disk` (second half): open the images.

Run as the vault. With the right key every file comes back exactly as
it went in, which a SHA-256 fingerprint per file proves.
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from app.commands.render import Subparsers, labelled
from app.errors import VaultError
from app.keys.store import load_keys
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.archive import unpack_archive
from app.vault.images import IMAGE_NAMES, file_digests, read_image
from app.vault.sectors import unseal


def register(subparsers: Subparsers) -> None:
    """Adds `app open` to the parser."""
    subparsers.add_parser("open", help="open both images and verify").set_defaults(
        run=run
    )


def _unsealed_digests(
    cipher: str, key: tuple[int, ...], settings: Settings, log: Logger
) -> dict[str, str]:
    """Unseals one image into a scratch folder and fingerprints its files."""
    image = read_image(settings.disk_dir, cipher, log=log)
    # The scratch folder disappears with the block, so nothing of the
    # opened disk stays behind.
    with tempfile.TemporaryDirectory() as scratch:
        unpack_archive(unseal(image, cipher=cipher, key=key), Path(scratch), log=log)
        return file_digests(Path(scratch))


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Opens both images and raises `VaultError` unless every file matches."""
    log.info("Opening...", command=args.command)
    # The vault holds the keys, so it can open what it sealed.
    keys = load_keys(settings.keys_dir, log=log)
    # The original folder is the truth each opened file is compared with.
    expected = file_digests(settings.sample_dir)
    mismatches = 0
    for cipher, key in (
        ("shift", (keys.disk_shift,)),
        ("vigenere", keys.disk_vigenere),
    ):
        opened = _unsealed_digests(cipher, key, settings, log)
        write_line(f"Opened {IMAGE_NAMES[cipher]}")
        for name, digest in expected.items():
            ok = opened.get(name) == digest
            mismatches += not ok
            verdict = "matches" if ok else "DIFFERS"
            labelled(name, f"sha256 {verdict} {digest[:16]}", width=20)
        # A file that came out but was never in the folder is a mismatch too.
        mismatches += len(set(opened) - set(expected))
    if mismatches:
        raise VaultError(f"{mismatches} file(s) differ from the sample folder")
