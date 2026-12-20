"""Checks for the atomic file writer the answer key and the figures share."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.lib.files import replace_atomically


def _hello(path: Path) -> None:
    """Writes a whole file."""
    path.write_text("hello")


def test_the_text_lands_and_no_temporary_file_is_left(tmp_path: Path) -> None:
    # Property: the target holds what was written, and only the target exists.
    target = tmp_path / "deeper" / "x.txt"
    replace_atomically(target, _hello)
    assert target.read_text() == "hello"
    assert [p.name for p in target.parent.iterdir()] == ["x.txt"]


def test_a_failed_write_leaves_the_old_file_untouched(tmp_path: Path) -> None:
    # Property: a writer that fails halfway changes nothing and leaves no temporary.
    target = tmp_path / "x.txt"
    target.write_text("old")

    def broken(path: Path) -> None:
        """Writes half a file, then fails."""
        path.write_text("half")
        raise OSError("disk full")

    with pytest.raises(OSError, match="disk full"):
        replace_atomically(target, broken)
    assert target.read_text() == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["x.txt"]
