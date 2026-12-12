"""Checks for disk image files and folder fingerprints."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.errors import VaultError
from app.logging_setup import Logger
from app.vault.images import file_digests, read_image, write_image


def test_image_round_trips_under_its_name(tmp_path: Path, log: Logger) -> None:
    # Property: a written image reads back identical, under the cipher's name.
    path = write_image(tmp_path, "shift", b"abc", log=log)
    assert path.name == "disk-shift.img"
    assert read_image(tmp_path, "shift", log=log) == b"abc"


def test_missing_image_names_the_disk_step(tmp_path: Path, log: Logger) -> None:
    # Property: a missing image is a VaultError that says to seal first.
    with pytest.raises(VaultError, match="make disk"):
        read_image(tmp_path, "vigenere", log=log)


def test_digests_cover_nested_files(tmp_path: Path) -> None:
    # Property: every regular file is listed by relative name with its SHA-256.
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.txt").write_bytes(b"hi")
    assert file_digests(tmp_path) == {"sub/a.txt": hashlib.sha256(b"hi").hexdigest()}


def test_unwritable_image_folder_is_a_vault_error(tmp_path: Path, log: Logger) -> None:
    # Property: a file where the folder should be is a named failure, not an OSError.
    blocker = tmp_path / "disk"
    blocker.write_text("a file, not a folder")
    with pytest.raises(VaultError, match="cannot write disk-shift.img"):
        write_image(blocker, "shift", b"abc", log=log)


def test_unreadable_image_is_a_vault_error(
    tmp_path: Path, log: Logger, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Property: an unreadable image is a named failure that says to reseal.
    write_image(tmp_path, "shift", b"abc", log=log)

    def refuse(_self: Path) -> bytes:
        """Stands in for a read the operating system refuses."""
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "read_bytes", refuse)
    with pytest.raises(VaultError, match="make disk"):
        read_image(tmp_path, "shift", log=log)
