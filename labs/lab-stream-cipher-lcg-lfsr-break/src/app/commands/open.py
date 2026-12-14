"""Steps 4 and 6 of the lecture, `make disk` and `make control` (second half):
open the images and check every file.

Run as the vault. With the right key every file comes back exactly as
it went in, which a SHA-256 fingerprint per file shows.
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from app.commands.disk_plan import TARGETS, sealed_draw
from app.commands.render import Subparsers, table
from app.errors import VaultError
from app.keys.store import load_draw, load_key
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.archive import unpack_archive
from app.vault.images import IMAGE_KEYS, IMAGE_NAMES, file_digests, read_image
from app.vault.sectors import apply_keystream


def register(subparsers: Subparsers) -> None:
    """Adds `app open <disk|control>` to the parser."""
    parser = subparsers.add_parser("open", help="open the images and verify")
    parser.add_argument("target", choices=list(TARGETS))
    parser.set_defaults(run=run)


def _opened_digests(name: str, settings: Settings, log: Logger) -> dict[str, str]:
    """Opens one image into a scratch folder and fingerprints its files."""
    # The key first: with none stored the error names `make keys`.
    key = load_key(IMAGE_KEYS[name], settings.keys_dir, log=log)
    image = read_image(settings.disk_dir, name, log=log)
    # The scratch folder disappears with the block, so nothing of the
    # opened disk stays behind.
    with tempfile.TemporaryDirectory() as scratch:
        # m = c XOR z: the same call that sealed the image opens it.
        archive = apply_keystream(image, key)
        unpack_archive(archive, Path(scratch), log=log)
        return file_digests(Path(scratch))


def _refuse_older_keys(target: str, settings: Settings, log: Logger) -> None:
    """Refuses images sealed under keys that have since been drawn again."""
    sealed = sealed_draw(target, settings, log=log)
    # No record means no image was sealed: the missing-image line says so.
    # A different draw means the stored keys are not the ones that sealed
    # the images, and opening would give noise instead of files.
    if sealed is not None and sealed != load_draw(settings.keys_dir, log=log):
        raise VaultError(
            f"the images were sealed under older keys: run `make {target}` "
            "again to seal under the current ones"
        )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Opens every image of the target; raises `VaultError` unless all files match."""
    target: str = args.target
    log.info("Opening...", target=target)
    _refuse_older_keys(target, settings, log)
    # The original files are the truth each opened file is compared with.
    expected = file_digests(settings.sample_dir)
    mismatches = 0
    for name in TARGETS[target]:
        opened = _opened_digests(name, settings, log)
        write_line(f"Opened {IMAGE_NAMES[name]}")
        rows = []
        # A file that came out but was never expected counts as a mismatch too.
        for file in sorted(set(expected) | set(opened)):
            ok = opened.get(file) == expected.get(file)
            mismatches += not ok
            rows.append(
                [file, opened.get(file, "-"), "yes" if ok else "no"],
            )
        table(["file", "sha256", "matches the sample folder"], rows)
    if mismatches:
        raise VaultError(f"{mismatches} file(s) differ from the originals")
