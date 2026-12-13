"""Checks for saving and loading what Eve found."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.attacks.findings import Finding, read_finding, write_finding
from app.errors import AttackError
from app.logging_setup import Logger


def test_finding_round_trip_has_no_timing_fields(tmp_path: Path, log: Logger) -> None:
    # Property: a finding reads back equal and the file holds only its four fields.
    finding = Finding("vigenere", (3, 1, 4), ("ABC", "DEF"), True)
    write_finding(finding, tmp_path, log=log)
    assert read_finding("vigenere", tmp_path, log=log) == finding
    payload = json.loads((tmp_path / "vigenere.json").read_text())
    assert sorted(payload) == ["confident", "key", "plaintexts", "target"]


def test_missing_finding_names_the_break_step(tmp_path: Path, log: Logger) -> None:
    # Property: a finding that was never written says which step makes it.
    with pytest.raises(AttackError, match="make break-disk"):
        read_finding("disk-shift", tmp_path, log=log)


def test_unknown_target_is_refused(tmp_path: Path, log: Logger) -> None:
    # Property: a target outside the known six never becomes a file name.
    with pytest.raises(AttackError, match="unknown target"):
        write_finding(Finding("../x", (), (), True), tmp_path, log=log)


def test_damaged_finding_is_an_attack_error(tmp_path: Path, log: Logger) -> None:
    # Property: broken JSON is reported as a damaged finding, not a crash.
    (tmp_path / "caesar.json").write_text("{nope")
    with pytest.raises(AttackError, match="damaged"):
        read_finding("caesar", tmp_path, log=log)


def test_unwritable_findings_folder_is_an_attack_error(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a file where the folder should be is a named failure, not an OSError.
    blocker = tmp_path / "findings"
    blocker.write_text("a file, not a folder")
    with pytest.raises(AttackError, match="cannot write caesar.json"):
        write_finding(Finding("caesar", (1,), ("A",), True), blocker, log=log)


def test_non_text_finding_is_an_attack_error(tmp_path: Path, log: Logger) -> None:
    # Property: bytes that are not UTF-8 are a named failure that says what to rerun.
    (tmp_path / "caesar.json").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(AttackError, match="make break-caesar"):
        read_finding("caesar", tmp_path, log=log)
