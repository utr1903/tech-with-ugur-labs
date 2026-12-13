"""Step 4 of the lecture, `make break-disk`.

Eve reads each sealed image from the disk volume, solves the generator on
the zero blocks at its end, runs it backwards to the first byte and
decrypts the whole image. Her only input is the two image files.
"""

from __future__ import annotations

from app.attacks.disk_break import (
    DiskFinding,
    ImageFinding,
    finding_from,
    nothing_found,
    walk_back,
)
from app.attacks.disk_solve import solve_tail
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
    """Runs the break on one image, printing each stage as it happens."""
    solved = solve_tail(image, family)
    show_public_fact(IMAGE_NAMES[family], image, solved.tail)
    show_solved(solved)
    if solved.key is None:
        return nothing_found(family)
    # The whole image from the last sector to the first, by stepping back.
    plain, start = walk_back(image, solved.key)
    finding = finding_from(solved, plain, start)
    show_backwards(solved, plain, finding)
    show_archive(finding)
    return finding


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
