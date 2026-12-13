"""Checks for saving and loading keys, scenario, used offsets and the draw."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.errors import KeyStoreError
from app.generators.hashctr import HashKey
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keys.scenario import Scenario
from app.keys.store import (
    load_draw,
    load_key,
    load_scenario,
    load_used,
    save_draw,
    save_key,
    save_scenario,
    save_used,
    wire_key_name,
)
from app.keystream.generator import GeneratorKey
from app.logging_setup import Logger

_LFSR = LfsrKey(127, (1 << 127) | (0x5A5A5A5A5A5A5A5A << 40) | 1, (1 << 127) - 3)
_KEYS: dict[str, GeneratorKey] = {
    "lcg": LcgKey(1664525, 1013904223, 2**32, 12345),
    "secret": LcgKey(3_000_000_017, 99, 4_294_967_291, 4_294_967_290),
    "lfsr": _LFSR,
    "control": HashKey(bytes(range(32))),
}


@pytest.mark.parametrize("name", _KEYS)
def test_each_key_type_round_trips(name: str, tmp_path: Path, log: Logger) -> None:
    # Property: a key reads back equal, including 127-bit integers.
    save_key(name, _KEYS[name], tmp_path, log=log)
    assert load_key(name, tmp_path, log=log) == _KEYS[name]


def test_the_family_field_says_which_key_a_file_holds(
    tmp_path: Path, log: Logger
) -> None:
    # Property: three families on disk, and the control secret is hex.
    for name, family in (("lcg", "lcg"), ("lfsr", "lfsr"), ("control", "control")):
        save_key(name, _KEYS[name], tmp_path, log=log)
        payload = json.loads((tmp_path / f"key-{name}.json").read_text())
        assert payload["family"] == family
    assert payload["secret"] == bytes(range(32)).hex()


def test_a_missing_key_names_the_keys_step(tmp_path: Path, log: Logger) -> None:
    # Property: absence tells the reader which step to run first.
    with pytest.raises(KeyStoreError, match="make keys"):
        load_key("lcg-wire", tmp_path, log=log)


@pytest.mark.parametrize(
    "edit",
    [
        {"family": "stream"},
        {"modulus": 1},
        {"start": "7"},
        {"multiplier": 2**40},
        {"family": "lfsr"},
    ],
)
def test_a_hand_edited_file_is_rejected(
    edit: dict[str, object], tmp_path: Path, log: Logger
) -> None:
    # Property: unknown family, impossible numbers and wrong types are KeyStoreErrors.
    save_key("lcg", _KEYS["lcg"], tmp_path, log=log)
    path = tmp_path / "key-lcg.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), **edit}))
    with pytest.raises(KeyStoreError, match="make keys"):
        load_key("lcg", tmp_path, log=log)


def test_bad_control_and_lfsr_files_are_rejected(tmp_path: Path, log: Logger) -> None:
    # Property: a short or non-hex secret and an impossible register are refused.
    (tmp_path / "key-c.json").write_text('{"family": "control", "secret": "zz"}')
    (tmp_path / "key-d.json").write_text('{"family": "control", "secret": "ab"}')
    (tmp_path / "key-e.json").write_text('{"family": "control", "secret": 5}')
    (tmp_path / "key-f.json").write_text(
        '{"family": "lfsr", "length": 5, "polynomial": 3, "state": 1}'
    )
    for name in "cdef":
        with pytest.raises(KeyStoreError, match="make keys"):
            load_key(name, tmp_path, log=log)


def test_scenario_round_trips_and_missing_names_the_keys_step(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the scenario survives the store; absence names `make keys`.
    with pytest.raises(KeyStoreError, match="make keys"):
        load_scenario(tmp_path, log=log)
    save_scenario(Scenario(7, 107), tmp_path, log=log)
    assert load_scenario(tmp_path, log=log) == Scenario(7, 107)


def test_scenario_malformed_is_rejected(tmp_path: Path, log: Logger) -> None:
    # Property: broken JSON, wrong shapes and a length the lab never draws are refused.
    path = tmp_path / "scenario.json"
    for text in ("{nope", json.dumps({"seed": 1}), '{"seed": 1, "lfsr_length": 64}'):
        path.write_text(text)
        with pytest.raises(KeyStoreError, match="make keys"):
            load_scenario(tmp_path, log=log)


def test_used_is_zero_before_any_save_and_per_key_name(
    tmp_path: Path, log: Logger
) -> None:
    # Property: 0 when never saved; each key keeps its own offset in one file.
    assert load_used("lcg-wire", tmp_path, log=log) == 0
    save_used("lcg-wire", 120, tmp_path, log=log)
    save_used("lfsr-wire", 7, tmp_path, log=log)
    assert load_used("lcg-wire", tmp_path, log=log) == 120
    assert load_used("lfsr-wire", tmp_path, log=log) == 7
    assert load_used("control-wire", tmp_path, log=log) == 0
    assert json.loads((tmp_path / "used.json").read_text()) == {
        "lcg-wire": 120,
        "lfsr-wire": 7,
    }
    assert not list(tmp_path.glob("*.tmp"))


def test_a_damaged_used_file_is_rejected(tmp_path: Path, log: Logger) -> None:
    # Property: a wrong type or a negative offset is a KeyStoreError.
    path = tmp_path / "used.json"
    for text in ('{"lcg-wire": "x"}', '{"lcg-wire": -1}', "[1]"):
        path.write_text(text)
        with pytest.raises(KeyStoreError, match="make keys"):
            load_used("lcg-wire", tmp_path, log=log)


def test_draw_counts_from_zero(tmp_path: Path, log: Logger) -> None:
    # Property: 0 before any draw; a saved number is read back.
    assert load_draw(tmp_path, log=log) == 0
    save_draw(3, tmp_path, log=log)
    assert load_draw(tmp_path, log=log) == 3


def test_wire_key_names_follow_the_session() -> None:
    # Property: "<session>-wire".
    assert wire_key_name("lcg-secret") == "lcg-secret-wire"


def test_a_bad_key_file_error_carries_no_number_of_the_file(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the reader line names the file only; no digit run of the
    # edited value appears in the message or in the chained cause.
    save_key("lcg", _KEYS["lcg"], tmp_path, log=log)
    path = tmp_path / "key-lcg.json"
    path.write_text(
        json.dumps({**json.loads(path.read_text()), "start": 9876543210123})
    )
    with pytest.raises(KeyStoreError) as caught:
        load_key("lcg", tmp_path, log=log)
    text = str(caught.value) + str(caught.value.__cause__)
    assert "key-lcg.json" in text
    assert not re.search(r"\d{4,}", text)
