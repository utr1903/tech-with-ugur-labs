"""Checks for storing and loading what Eve found."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.attacks import findings
from app.attacks.findings import read_finding, write_finding
from app.errors import AttackError
from app.logging_setup import Logger


@pytest.fixture(autouse=True)
def _demo_target(monkeypatch: pytest.MonkeyPatch) -> None:
    """Makes `demo` a known target, standing in for a real break."""
    monkeypatch.setattr(findings, "TARGETS", ("demo",))


def test_a_finding_round_trips(tmp_path: Path, log: Logger) -> None:
    # Property: a JSON object with hex bytes and nesting comes back unchanged.
    payload = {"key": "00ff", "messages": ["6162", ""], "nested": {"n": 3}}
    write_finding("demo", payload, tmp_path, log=log)
    assert read_finding("demo", tmp_path, log=log) == payload


def test_the_file_is_the_same_every_time(tmp_path: Path, log: Logger) -> None:
    # Property: no timings and sorted keys, so two writes give identical bytes.
    write_finding("demo", {"b": 1, "a": 2}, tmp_path, log=log)
    first = (tmp_path / "demo.json").read_bytes()
    write_finding("demo", {"a": 2, "b": 1}, tmp_path, log=log)
    assert (tmp_path / "demo.json").read_bytes() == first


def test_a_missing_finding_names_the_step(tmp_path: Path, log: Logger) -> None:
    # Property: the error tells the reader which make step to run.
    with pytest.raises(AttackError, match="make break-demo"):
        read_finding("demo", tmp_path, log=log)


@pytest.mark.parametrize("text", ["{not json", "[1, 2]"])
def test_a_damaged_finding_is_refused(tmp_path: Path, log: Logger, text: str) -> None:
    # Property: bad JSON, or JSON that is not an object, raises AttackError.
    (tmp_path / "demo.json").write_text(text)
    with pytest.raises(AttackError, match="damaged"):
        read_finding("demo", tmp_path, log=log)


def test_an_unknown_target_is_refused(tmp_path: Path, log: Logger) -> None:
    # Property: a name outside TARGETS is never turned into a file.
    with pytest.raises(AttackError, match="unknown target"):
        write_finding("unknown", {}, tmp_path, log=log)
    assert list(tmp_path.iterdir()) == []


def test_no_temporary_file_is_left_behind(tmp_path: Path, log: Logger) -> None:
    # Property: the rename completes, so only the finished file remains.
    write_finding("demo", {"a": 1}, tmp_path, log=log)
    assert [p.name for p in tmp_path.iterdir()] == ["demo.json"]
