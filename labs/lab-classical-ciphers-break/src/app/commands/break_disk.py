"""Step four of the lecture, continued: Eve breaks the sealed disk images.

A tar archive ends in zeros and starts with the magic `ustar`, so the
last bytes of the image are the key itself. No guessing, no statistics.
"""

from __future__ import annotations

from app.attacks.disk_attack import DiskResult, break_disk_shift, break_disk_vigenere
from app.attacks.findings import Finding, write_finding
from app.commands.render import hex_key, labelled
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.vault.images import IMAGE_NAMES, read_image


def _report(cipher: str, result: DiskResult) -> None:
    """Prints one image's recovered key and whether the archive check passed."""
    check = "confirmed" if result.confirmed else "NOT confirmed"
    unit = "byte" if len(result.key) == 1 else "bytes"
    labelled(
        IMAGE_NAMES[cipher],
        f"key {hex_key(result.key)} ({len(result.key)} {unit}), ustar check {check}",
        width=20,
    )


def break_disk_target(settings: Settings, log: Logger) -> None:
    """Breaks both sealed images and records one finding each."""
    # Both images are broken before anything is written, so a damaged
    # second image cannot leave a half-finished pair of findings.
    shift_result = break_disk_shift(read_image(settings.disk_dir, "shift", log=log))
    vigenere_result = break_disk_vigenere(
        read_image(settings.disk_dir, "vigenere", log=log)
    )
    write_line("Breaking the two disk images, no key")
    # One finding per image, so the verifier can judge each key on its own;
    # a disk finding has no plaintexts, its `confident` is the ustar check.
    for cipher, result in (("shift", shift_result), ("vigenere", vigenere_result)):
        write_finding(
            Finding(f"disk-{cipher}", result.key, (), result.confirmed),
            settings.findings_dir,
            log=log,
        )
        _report(cipher, result)
