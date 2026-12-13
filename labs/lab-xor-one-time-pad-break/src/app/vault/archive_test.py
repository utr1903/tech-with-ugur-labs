"""Checks for packing a folder into a tar archive and back."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

import pytest

from app.errors import VaultError
from app.logging_setup import Logger
from app.vault.archive import append_file, pack_folder, unpack_archive, zero_tail
from app.xor.core import xor_bytes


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


def test_append_keeps_the_prefix_and_unpacks_to_old_plus_new(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the new entry lands in the end zeros; earlier bytes are untouched.
    old = pack_folder(_folder(tmp_path), log=log)
    new = append_file(old, "note.txt", b"added\n", log=log)
    assert len(new) == len(old)
    start = len(old) - zero_tail(old)
    assert new[:start] == old[:start]
    unpack_archive(new, tmp_path / "out", log=log)
    assert (tmp_path / "out" / "a.txt").read_text() == "alpha\n"
    assert (tmp_path / "out" / "note.txt").read_text() == "added\n"


def test_xor_of_old_and_new_is_zero_outside_the_new_entry(
    tmp_path: Path, log: Logger
) -> None:
    # Property: old XOR new is zero before the entry and after its two blocks.
    old = pack_folder(_folder(tmp_path), log=log)
    new = append_file(old, "note.txt", b"added\n", log=log)
    diff = xor_bytes(old, new)
    # The entry begins at the next 512-byte block after the last content.
    entry = -(-(len(old) - zero_tail(old)) // 512) * 512
    assert diff[:entry] == bytes(entry)
    # A header block and one content block carry the entry.
    assert diff[entry + 1024 :] == bytes(len(old) - entry - 1024)
    assert diff[entry : entry + 512] != bytes(512)


def test_append_uses_the_same_header_rules_as_pack(tmp_path: Path, log: Logger) -> None:
    # Property: the added entry has mode 0644, time 0, owner 0 and no names.
    old = pack_folder(_folder(tmp_path), log=log)
    new = append_file(old, "note.txt", b"added\n", log=log)
    with tarfile.open(fileobj=io.BytesIO(new)) as tar:
        info = tar.getmember("note.txt")
    assert (info.mode, info.mtime, info.uid, info.gid) == (0o644, 0, 0, 0)
    assert (info.uname, info.gname) == ("", "")


def test_append_larger_than_the_zero_tail_is_refused(
    tmp_path: Path, log: Logger
) -> None:
    # Property: an addition that cannot fit before the end is a VaultError.
    old = pack_folder(_folder(tmp_path), log=log)
    with pytest.raises(VaultError, match="zero bytes"):
        append_file(old, "big.bin", bytes(zero_tail(old)), log=log)


def test_append_that_fits_the_tail_but_not_the_end_blocks_is_refused(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the archive must keep its size, so the end blocks must fit too.
    old = pack_folder(_folder(tmp_path), log=log)
    size = zero_tail(old) - 512 - 512
    with pytest.raises(VaultError, match="does not fit"):
        append_file(old, "big.bin", bytes(size + 1), log=log)


def test_real_sample_folder_leaves_room_and_the_real_addition_fits(
    sample_folder: Path, sample_addition: Path, log: Logger
) -> None:
    # Property: the shipped folder ends in at least two sectors of zeros,
    # and the shipped note fits inside them.
    old = pack_folder(sample_folder, log=log)
    assert zero_tail(old) >= 1024
    note = (sample_addition / "new-entry.txt").read_bytes()
    assert len(note) <= 400
    assert len(append_file(old, "new-entry.txt", note, log=log)) == len(old)
