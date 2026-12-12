"""Checks for saving and loading keys and sent messages."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.errors import KeyStoreError
from app.keys.generate import generate_keys
from app.keys.store import (
    Sent,
    forget_sent,
    load_keys,
    load_sent,
    save_keys,
    save_sent,
)
from app.logging_setup import Logger


def test_keys_round_trip_through_store(tmp_path: Path, log: Logger) -> None:
    # Property: what is saved is exactly what is loaded, in sorted-key JSON.
    keys = generate_keys(9)
    save_keys(keys, tmp_path, log=log)
    assert load_keys(tmp_path, log=log) == keys
    text = (tmp_path / "keys.json").read_text()
    assert text.endswith("\n")
    assert list(json.loads(text)) == sorted(json.loads(text))


def test_load_keys_missing_names_the_keys_step(tmp_path: Path, log: Logger) -> None:
    # Property: a missing key file tells the reader which step to run first.
    with pytest.raises(KeyStoreError, match="make keys"):
        load_keys(tmp_path, log=log)


def test_load_keys_malformed_is_rejected(tmp_path: Path, log: Logger) -> None:
    # Property: broken JSON and wrong shapes are KeyStoreErrors.
    (tmp_path / "keys.json").write_text("{not json")
    with pytest.raises(KeyStoreError, match="make keys"):
        load_keys(tmp_path, log=log)
    (tmp_path / "keys.json").write_text(json.dumps({"seed": 1}))
    with pytest.raises(KeyStoreError, match="make keys"):
        load_keys(tmp_path, log=log)


def test_sent_round_trip_and_missing_names_the_cipher_step(
    tmp_path: Path, log: Logger
) -> None:
    # Property: sent records round trip; a missing one names its command.
    save_sent("caesar", ["HELLO", "WORLD"], [3], tmp_path, log=log)
    sent = load_sent("caesar", tmp_path, log=log)
    assert sent == Sent("caesar", ("HELLO", "WORLD"), (3,))
    with pytest.raises(KeyStoreError, match="make vigenere"):
        load_sent("vigenere", tmp_path, log=log)


def test_load_sent_rejects_a_record_for_another_cipher(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a file that claims a different cipher is not accepted.
    save_sent("caesar", ["HELLO"], [3], tmp_path, log=log)
    (tmp_path / "sent-control.json").write_text(
        (tmp_path / "sent-caesar.json").read_text()
    )
    with pytest.raises(KeyStoreError, match="make control"):
        load_sent("control", tmp_path, log=log)


def test_load_sent_malformed_names_the_cipher_step(tmp_path: Path, log: Logger) -> None:
    # Property: broken JSON and a wrong shape both name the step to rerun.
    (tmp_path / "sent-caesar.json").write_text("[1")
    with pytest.raises(KeyStoreError, match="make caesar"):
        load_sent("caesar", tmp_path, log=log)
    (tmp_path / "sent-caesar.json").write_text(
        json.dumps({"cipher": "caesar", "messages": ["A"], "key": "x"})
    )
    with pytest.raises(KeyStoreError, match="make caesar"):
        load_sent("caesar", tmp_path, log=log)


def test_forget_sent_removes_records_but_keeps_keys(
    tmp_path: Path, log: Logger
) -> None:
    # Property: only sent records go; the key file stays.
    save_keys(generate_keys(1), tmp_path, log=log)
    save_sent("caesar", ("AB",), (3,), tmp_path, log=log)
    assert forget_sent(tmp_path, log=log) == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == ["keys.json"]
