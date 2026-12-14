"""Step 4 of the lecture, `make break-disk`.

Eve reads each sealed image from the disk volume, solves the generator on
the zero blocks at its end, runs it backwards to the first byte and
decrypts the whole image. Her only input is the two image files.
"""

from __future__ import annotations

from app.attacks.disk_break import DiskFinding, ImageFinding, break_image
from app.attacks.findings import write_finding
from app.attacks.findings_codec import encode
from app.commands.break_disk_show import (
    show_archive,
    show_backwards,
    show_public_fact,
)
from app.commands.break_disk_solved import show_solved
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.images import IMAGE_NAMES, read_image


def _break_one(family: str, image: bytes) -> ImageFinding:
    """Runs the attack's break on one image, then prints each of its stages."""
    broken = break_image(image, family)
    solved = broken.solved
    show_public_fact(IMAGE_NAMES[family], image, solved.tail)
    show_solved(solved)
    # Nothing was decrypted, so there is no archive to show.
    if solved.key is None:
        return broken.finding
    show_backwards(solved, broken.plain, broken.finding)
    show_archive(broken.finding)
    return broken.finding


def break_disk_target(settings: Settings, log: Logger) -> None:
    """Step 4: both images, the LCG's and the LFSR's."""
    # Both images are read first, so a missing one is one line and no
    # half a printout.
    lcg = read_image(settings.disk_dir, "lcg", log=log)
    lfsr = read_image(settings.disk_dir, "lfsr", log=log)
    found_lcg = _break_one("lcg", lcg)
    write_line()
    found_lfsr = _break_one("lfsr", lfsr)
    write_finding(
        "disk",
        encode("disk", DiskFinding(found_lcg, found_lfsr)),
        settings.findings_dir,
        log=log,
    )
