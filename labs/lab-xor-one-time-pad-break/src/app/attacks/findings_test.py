"""Checks for storing and loading what Eve found."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.attacks.cribdrag import Placement
from app.attacks.findings import (
    TARGETS,
    ColumnFinding,
    ControlFinding,
    CribFinding,
    DiskFinding,
    read_finding,
    write_finding,
)
from app.attacks.snapshot_diff import SnapshotFinding
from app.errors import AttackError
from app.logging_setup import Logger


def test_a_crib_finding_round_trips(tmp_path: Path, log: Logger) -> None:
    # Property: bytes and an infinite score survive the JSON file unchanged.
    finding = CribFinding(
        (
            Placement(b" Mr. Darcy", 62, b"\x00 and hims", -3.5),
            Placement(b"x" * 9, 1, b"", float("-inf")),
        )
    )
    write_finding("cribdrag", finding, tmp_path, log=log)
    assert read_finding("cribdrag", tmp_path, log=log) == finding


def test_a_column_finding_round_trips(tmp_path: Path, log: Logger) -> None:
    # Property: recovered plaintexts come back byte for byte.
    finding = ColumnFinding((b"abc\x00\xff", b"de"))
    write_finding("restart", finding, tmp_path, log=log)
    assert read_finding("restart", tmp_path, log=log) == finding


def test_the_file_is_the_same_every_time(tmp_path: Path, log: Logger) -> None:
    # Property: no timings, so two writes give identical bytes.
    finding = ColumnFinding((b"abc",))
    write_finding("restart", finding, tmp_path, log=log)
    first = (tmp_path / "restart.json").read_bytes()
    write_finding("restart", finding, tmp_path, log=log)
    assert (tmp_path / "restart.json").read_bytes() == first


def test_a_missing_finding_names_the_step(tmp_path: Path, log: Logger) -> None:
    # Property: the error tells the reader which make step to run.
    with pytest.raises(AttackError, match="make break-restart"):
        read_finding("restart", tmp_path, log=log)


def test_damaged_and_unknown_findings_are_refused(tmp_path: Path, log: Logger) -> None:
    # Property: bad JSON, a wrong kind and an unknown target raise AttackError.
    (tmp_path / "restart.json").write_text("{not json")
    with pytest.raises(AttackError, match="damaged"):
        read_finding("restart", tmp_path, log=log)
    with pytest.raises(AttackError, match="unknown target"):
        read_finding("unknown", tmp_path, log=log)
    with pytest.raises(AttackError, match="not a cribdrag finding"):
        write_finding("cribdrag", ColumnFinding((b"a",)), tmp_path, log=log)
    assert "restart" in TARGETS


def test_a_snapshot_finding_round_trips(tmp_path: Path, log: Logger) -> None:
    # Property: sector numbers, the name and every content byte survive.
    finding = SnapshotFinding((47, 48), "new-entry.txt", b"note\n\x00\xff")
    write_finding("snapshot", finding, tmp_path, log=log)
    assert read_finding("snapshot", tmp_path, log=log) == finding


@pytest.mark.parametrize("padding_key", [b"\x01\x02\x03", None])
def test_a_disk_finding_round_trips(
    tmp_path: Path, log: Logger, padding_key: bytes | None
) -> None:
    # Property: both keys come back, and a missing padding key stays missing.
    finding = DiskFinding(3, True, b"\x01\x02\x03", padding_key)
    write_finding("disk", finding, tmp_path, log=log)
    assert read_finding("disk", tmp_path, log=log) == finding


def test_a_control_finding_round_trips(tmp_path: Path, log: Logger) -> None:
    # Property: the three nested attacks, the decoy and its key survive the file.
    finding = ControlFinding(
        CribFinding((Placement(b" Mr. Darcy", 3, b"\x01ab", float("-inf")),)),
        ColumnFinding((b"abc\xff",)),
        DiskFinding(7, False, b"", None),
        b"hello",
        b"\x00\x01\x02\x03\x04",
    )
    write_finding("otp", finding, tmp_path, log=log)
    assert read_finding("otp", tmp_path, log=log) == finding
