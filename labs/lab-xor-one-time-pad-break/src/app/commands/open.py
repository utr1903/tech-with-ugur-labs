"""Steps 1, 4 and 5 of the lecture, `make otp`, `make snapshot` and
`make disk` (second half): open the images and check every file.

Run as the vault. With the right key every file comes back exactly as
it went in, which a SHA-256 fingerprint per file proves.
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from app.commands.disk_plan import TARGETS, expected_digests, image_names, transform
from app.commands.render import Subparsers, labelled
from app.errors import VaultError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.archive import unpack_archive
from app.vault.images import IMAGE_NAMES, file_digests, read_image


def register(subparsers: Subparsers) -> None:
    """Adds `app open <otp|snapshot|repeat>` to the parser."""
    parser = subparsers.add_parser("open", help="open the images and verify")
    parser.add_argument("target", choices=TARGETS)
    parser.set_defaults(run=run)


def _opened_digests(
    target: str, name: str, settings: Settings, log: Logger
) -> dict[str, str]:
    """Opens one image into a scratch folder and fingerprints its files."""
    image = read_image(settings.disk_dir, name, log=log)
    # The scratch folder disappears with the block, so nothing of the
    # opened disk stays behind.
    with tempfile.TemporaryDirectory() as scratch:
        archive = transform(target, image, settings, log)
        unpack_archive(archive, Path(scratch), log=log)
        return file_digests(Path(scratch))


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Opens every image of the target; raises `VaultError` unless all files match."""
    target: str = args.target
    log.info("Opening...", target=target)
    mismatches = 0
    for name in image_names(target):
        # The original files are the truth each opened file is compared with.
        expected = expected_digests(name, settings)
        opened = _opened_digests(target, name, settings, log)
        write_line(f"Opened {IMAGE_NAMES[name]}")
        for file, digest in expected.items():
            ok = opened.get(file) == digest
            mismatches += not ok
            verdict = "matches" if ok else "DIFFERS"
            labelled(file, f"sha256 {verdict} {digest[:16]}", width=22)
        # A file that came out but was never expected is a mismatch too.
        mismatches += len(set(opened) - set(expected))
    if mismatches:
        raise VaultError(f"{mismatches} file(s) differ from the originals")
