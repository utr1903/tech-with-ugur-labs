"""Checks for comparing the disk finding with both keys and the sample folder."""

from __future__ import annotations

import dataclasses
from pathlib import Path

from app.keys.conftest import make_entropy
from app.keys.draw import draw_lcg_secret, draw_lfsr
from app.logging_setup import Logger
from app.verify.disk import disk_result
from app.verify.key_checks import NO_GENERATOR
from app.verify.key_checks_test import shared_factor_key
from app.verify.report import Check, stale_hint
from app.verify.scenes_sample_test import disk_scene


def _failed(checks: tuple[Check, ...]) -> set[str]:
    """The names of the rows that did not match."""
    return {check.name for check in checks if not check.passed}


def test_honest_breaks_of_both_images_match_every_row(
    sample_folder: Path, log: Logger
) -> None:
    # Property: per image the key rows, the archive's SHA-256, the file
    # names and the magic all match Eve's real finding.
    lcg = draw_lcg_secret(make_entropy("disk-lcg"))
    lfsr = draw_lfsr(89, make_entropy("disk-lfsr"))
    truth, found = disk_scene(lcg, lfsr, sample_folder, log)
    result = disk_result(truth, found)
    names = [c.name for c in result.checks]
    for label in ("lcg image: ", "lfsr image: "):
        for row in ("archive sha256", "file names", "ustar magic"):
            assert label + row in names
    assert "lcg image: multipliers = gcd(Delta_0, mu)" in names
    assert "lfsr image: taps T(X)" in names
    assert _failed(result.checks) == set()


def test_a_shared_factor_image_matches_with_g_multipliers(
    sample_folder: Path, log: Logger
) -> None:
    # Property: g = 6 for the disk key; Eve reports 6 and every row matches.
    truth, found = disk_scene(
        shared_factor_key(), draw_lfsr(61, make_entropy("d")), sample_folder, log
    )
    assert found.lcg.multipliers == 6
    result = disk_result(truth, found)
    assert _failed(result.checks) == set()
    assert any(note.startswith("lcg image: 6 multipliers") for note in result.notes)


def test_each_changed_field_fails_only_its_own_row(
    sample_folder: Path, log: Logger
) -> None:
    # Property: a changed hash, a missing name or a false magic flag fails
    # exactly the row that compares it.
    truth, found = disk_scene(
        draw_lcg_secret(make_entropy("e")),
        draw_lfsr(61, make_entropy("e")),
        sample_folder,
        log,
    )
    digest = found.lcg.archive_sha256
    changed = {
        "lcg image: archive sha256": dataclasses.replace(
            found.lcg, archive_sha256=("0" if digest[0] != "0" else "1") + digest[1:]
        ),
        "lcg image: file names": dataclasses.replace(
            found.lcg, files=found.lcg.files[1:]
        ),
        "lcg image: ustar magic": dataclasses.replace(found.lcg, magic_ok=False),
    }
    for name, image in changed.items():
        assert _failed(
            disk_result(truth, dataclasses.replace(found, lcg=image)).checks
        ) == {name}


def test_the_expected_magic_is_read_from_the_true_archive(
    sample_folder: Path, log: Logger
) -> None:
    # Property: "yes" is what the archive's bytes 257..262 say; an archive
    # without the magic expects "no", and Eve's "yes" no longer matches.
    truth, found = disk_scene(
        draw_lcg_secret(make_entropy("g")),
        draw_lfsr(61, make_entropy("g")),
        sample_folder,
        log,
    )
    plain = dataclasses.replace(
        truth, archive=truth.archive[:257] + b"other\x00" + truth.archive[263:]
    )
    rows = {c.name: c for c in disk_result(plain, found).checks}
    magic = rows["lcg image: ustar magic"]
    assert (magic.expected, magic.found, magic.passed) == ("no", "yes", False)


def test_an_image_without_a_generator_fails_every_one_of_its_rows(
    sample_folder: Path, log: Logger
) -> None:
    # Property: the LFSR image with no key fails all its rows, saying so,
    # and the LCG image's rows are judged as before.
    truth, found = disk_scene(
        draw_lcg_secret(make_entropy("f")),
        draw_lfsr(61, make_entropy("f")),
        sample_folder,
        log,
    )
    empty = dataclasses.replace(
        found.lfsr, key=None, multipliers=0, archive_sha256="", files=(), magic_ok=False
    )
    result = disk_result(truth, dataclasses.replace(found, lfsr=empty))
    lfsr = [c for c in result.checks if c.name.startswith("lfsr image: ")]
    assert lfsr and all(not c.passed and c.found == NO_GENERATOR for c in lfsr)
    assert all(c.passed for c in result.checks if c.name.startswith("lcg image: "))
    assert stale_hint("disk", "seal") not in result.notes
