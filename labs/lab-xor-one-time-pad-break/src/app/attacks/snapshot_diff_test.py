"""Checks for reading an added file from two snapshots sealed under one pad."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.attacks.snapshot_diff import diff_snapshots
from app.commands.disk_plan import ADDITION
from app.errors import AttackError
from app.logging_setup import Logger
from app.vault.archive import append_file
from app.vault.sectors import SECTOR


def _header(name: bytes, size: bytes, magic: bytes = b"ustar") -> bytes:
    """Builds one sector with the three tar header fields the attack reads."""
    sector = bytearray(SECTOR)
    sector[: len(name)] = name
    sector[124 : 124 + len(size)] = size
    sector[257 : 257 + len(magic)] = magic
    return bytes(sector)


def test_the_added_file_is_read_exactly(
    snapshots: tuple[bytes, bytes],
    archive: bytes,
    addition: bytes,
    log: Logger,
) -> None:
    # Property: changed sectors, name and bytes all equal the truth.
    second = append_file(archive, ADDITION, addition, log=log)
    truth = tuple(
        i
        for i in range(len(archive) // SECTOR)
        if archive[i * SECTOR : (i + 1) * SECTOR]
        != second[i * SECTOR : (i + 1) * SECTOR]
    )
    finding = diff_snapshots(*snapshots)
    assert finding.changed_sectors == truth
    assert finding.name == ADDITION
    assert finding.content == addition


def test_identical_images_have_nothing_to_read() -> None:
    # Property: two equal images raise a plain error, not an empty finding.
    with pytest.raises(AttackError, match="identical"):
        diff_snapshots(bytes(2 * SECTOR), bytes(2 * SECTOR))


def test_an_image_that_is_not_whole_sectors_is_refused() -> None:
    # Property: a partial sector is an AttackError that says so.
    with pytest.raises(AttackError, match="whole"):
        diff_snapshots(bytes(SECTOR + 5), bytes(SECTOR + 5))


def test_a_changed_prose_sector_has_no_header_to_read() -> None:
    # Property: a difference with no tar header in it is reported, not guessed at.
    first = bytes(3 * SECTOR)
    second = bytearray(first)
    second[SECTOR + 7] = 0x41
    with pytest.raises(AttackError, match="header"):
        diff_snapshots(first, bytes(second))


def test_a_size_that_is_not_octal_is_refused() -> None:
    # Property: a corrupt size field is a plain reason, never a crash.
    second = _header(b"a.txt", b"12x45\0") + bytes(2 * SECTOR)
    with pytest.raises(AttackError, match="size"):
        diff_snapshots(bytes(3 * SECTOR), second)


def test_a_size_past_the_end_of_the_image_is_refused() -> None:
    # Property: content that would run past the images is refused.
    second = _header(b"a.txt", b"00000007777\0") + bytes(SECTOR)
    with pytest.raises(AttackError, match="past the end"):
        diff_snapshots(bytes(2 * SECTOR), second)


def test_a_name_that_is_not_utf8_is_refused() -> None:
    # Property: a name of arbitrary bytes is a plain reason, never a crash.
    second = _header(b"\xff\xfe.txt", b"00000000000\0") + bytes(2 * SECTOR)
    with pytest.raises(AttackError, match="not text"):
        diff_snapshots(bytes(3 * SECTOR), second)


def test_an_empty_name_is_refused() -> None:
    # Property: a header with no file name is reported as such.
    second = _header(b"", b"00000000000\0") + bytes(2 * SECTOR)
    with pytest.raises(AttackError, match="no file name"):
        diff_snapshots(bytes(3 * SECTOR), second)


def test_an_empty_size_field_is_refused() -> None:
    # Property: a size field with no digits is not read as zero.
    second = _header(b"a.txt", b"") + bytes(2 * SECTOR)
    with pytest.raises(AttackError, match="size"):
        diff_snapshots(bytes(3 * SECTOR), second)


def test_a_space_padded_size_still_parses() -> None:
    # Property: spaces around the octal digits are padding, not part of the size.
    second = _header(b"a.txt", b" 00000005 \0") + b"hello".ljust(SECTOR, b"\0")
    finding = diff_snapshots(bytes(2 * SECTOR), second)
    assert finding.name == "a.txt" and finding.content == b"hello"


def test_a_wrong_magic_that_is_not_zeros_is_refused() -> None:
    # Property: a sector whose magic is some other text is not a header.
    second = _header(b"a.txt", b"00000000000\0", b"PK\x03\x04\x01") + bytes(2 * SECTOR)
    with pytest.raises(AttackError, match="header"):
        diff_snapshots(bytes(3 * SECTOR), second)


def test_the_attack_does_not_use_the_archive_reader() -> None:
    # Property: the header is parsed by hand from the XOR, not by the vault.
    source = Path(__file__).with_name("snapshot_diff.py").read_text()
    assert "tarfile" not in source
    assert "app.vault.archive" not in source
