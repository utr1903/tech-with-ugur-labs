"""Checks for saving and loading pads, scenario, offset and sent records."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.errors import KeyStoreError
from app.keys.scenario import Scenario
from app.keys.store import (
    Refusal,
    Sent,
    has_sent,
    load_pad,
    load_scenario,
    load_sent,
    load_used,
    save_pad,
    save_scenario,
    save_sent,
    save_used,
)
from app.logging_setup import Logger


def test_pad_round_trips_as_raw_bytes(tmp_path: Path, log: Logger) -> None:
    # Property: a pad is stored as a raw binary file and read back exactly.
    pad = bytes(range(256))
    save_pad("otp-wire", pad, tmp_path, log=log)
    assert (tmp_path / "pad-otp-wire.bin").read_bytes() == pad
    assert load_pad("otp-wire", tmp_path, log=log) == pad


def test_missing_pad_names_the_keys_step(tmp_path: Path, log: Logger) -> None:
    # Property: a missing pad tells the reader which step to run first.
    with pytest.raises(KeyStoreError, match="make keys"):
        load_pad("otp-wire", tmp_path, log=log)


def test_scenario_round_trips_and_missing_names_the_keys_step(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the scenario survives the store; absence names `make keys`.
    with pytest.raises(KeyStoreError, match="make keys"):
        load_scenario(tmp_path, log=log)
    save_scenario(Scenario(7, 19), tmp_path, log=log)
    assert load_scenario(tmp_path, log=log) == Scenario(7, 19)


def test_scenario_malformed_is_rejected(tmp_path: Path, log: Logger) -> None:
    # Property: broken JSON and wrong shapes are KeyStoreErrors.
    (tmp_path / "scenario.json").write_text("{nope")
    with pytest.raises(KeyStoreError, match="make keys"):
        load_scenario(tmp_path, log=log)
    (tmp_path / "scenario.json").write_text(json.dumps({"seed": 1}))
    with pytest.raises(KeyStoreError, match="make keys"):
        load_scenario(tmp_path, log=log)


def test_used_offset_defaults_to_zero_and_round_trips(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a never-written offset is 0; a written one is kept.
    assert load_used(tmp_path, log=log) == 0
    save_used(1234, tmp_path, log=log)
    assert load_used(tmp_path, log=log) == 1234


def test_save_used_leaves_no_temporary_file_behind(tmp_path: Path, log: Logger) -> None:
    # Property: the offset is replaced in place, so only used.json remains.
    save_used(10, tmp_path, log=log)
    save_used(20, tmp_path, log=log)
    assert [p.name for p in tmp_path.iterdir()] == ["used.json"]
    assert load_used(tmp_path, log=log) == 20


def test_sent_round_trips_with_and_without_a_refusal(
    tmp_path: Path, log: Logger
) -> None:
    # Property: bytes survive as hex, and a refusal keeps both numbers.
    plain = Sent("otp", (b"\x00hi", b"yo\xff"), (0, 3), None)
    refused = Sent("restart", (b"ab",), (0,), Refusal(needed=240, left=17))
    for sent in (plain, refused):
        save_sent(sent, tmp_path, log=log)
        assert has_sent(sent.session, tmp_path)
        assert load_sent(sent.session, tmp_path, log=log) == sent


def test_missing_or_foreign_sent_record_names_the_session_step(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a missing or mislabelled record points at its own command.
    assert not has_sent("otp", tmp_path)
    with pytest.raises(KeyStoreError, match="make otp"):
        load_sent("otp", tmp_path, log=log)
    save_sent(Sent("otp", (b"a",), (0,), None), tmp_path, log=log)
    (tmp_path / "sent-restart.json").write_text(
        (tmp_path / "sent-otp.json").read_text()
    )
    with pytest.raises(KeyStoreError, match="make restart"):
        load_sent("restart", tmp_path, log=log)
