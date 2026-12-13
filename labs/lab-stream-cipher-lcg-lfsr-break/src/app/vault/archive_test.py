"""Checks for packing a folder into a tar archive and back."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import VaultError
from app.logging_setup import Logger
from app.vault.archive import pack_folder, unpack_archive, zero_tail


def _folder(root: Path) -> Path:
    """Makes a small folder with a nested file."""
    folder = root / "src"
    (folder / "sub").mkdir(parents=True)
    (folder / "a.txt").write_text("alpha\n")
    (folder / "sub" / "b.txt").write_text("beta\n")
    return folder


def test_pack_folder_is_reproducible_and_ends_in_zero_sector(
    tmp_path: Path, log: Logger
) -> None:
    # Property: same bytes every time; ends in zeros; ustar magic at 257.
    data = pack_folder(_folder(tmp_path), log=log)
    assert data == pack_folder(_folder(tmp_path / "again"), log=log)
    assert len(data) % 512 == 0 and data[-1024:] == bytes(1024)
    assert data[257:263] == b"ustar\x00"


def test_unpack_restores_files_with_relative_paths(tmp_path: Path, log: Logger) -> None:
    # Property: unpacking gives back every file, nested paths included.
    data = pack_folder(_folder(tmp_path), log=log)
    unpack_archive(data, tmp_path / "out", log=log)
    assert (tmp_path / "out" / "a.txt").read_text() == "alpha\n"
    assert (tmp_path / "out" / "sub" / "b.txt").read_text() == "beta\n"


def test_unpack_rejects_bytes_that_are_not_an_archive(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a wrongly decrypted image fails with a named error.
    with pytest.raises(VaultError):
        unpack_archive(b"\x07" * 1024, tmp_path / "out", log=log)


def test_pack_rejects_a_missing_folder(tmp_path: Path, log: Logger) -> None:
    # Property: packing a folder that does not exist is a vault error.
    with pytest.raises(VaultError):
        pack_folder(tmp_path / "nope", log=log)


def test_zero_tail_counts_the_trailing_zero_bytes() -> None:
    # Property: only zeros at the very end are counted.
    assert zero_tail(b"ab" + bytes(10)) == 10
    assert zero_tail(b"ab") == 0


def test_real_sample_folder_ends_in_at_least_two_zero_sectors(
    sample_folder: Path, log: Logger
) -> None:
    # Property: the shipped folder packs to an archive ending in 1024 or more zeros.
    assert zero_tail(pack_folder(sample_folder, log=log)) >= 1024
