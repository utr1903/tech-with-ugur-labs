"""Checks for storing and loading what Eve found."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.attacks.cribdrag import Placement
from app.attacks.findings import (
    TARGETS,
    ColumnFinding,
    CribFinding,
    read_finding,
    write_finding,
)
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
        read_finding("caesar", tmp_path, log=log)
    with pytest.raises(AttackError, match="not a cribdrag finding"):
        write_finding("cribdrag", ColumnFinding((b"a",)), tmp_path, log=log)
    assert "restart" in TARGETS
