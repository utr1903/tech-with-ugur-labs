"""Checks for the record of what alice sent."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import KeyStoreError
from app.keys.sent import Sent, has_sent, load_sent, save_sent
from app.logging_setup import Logger


def test_a_sent_record_round_trips(tmp_path: Path, log: Logger) -> None:
    # Property: messages and offsets survive the store, byte for byte.
    sent = Sent("lcg", (b"\x00abc", b"\xffxyz"), (0, 4))
    assert not has_sent("lcg", tmp_path)
    save_sent(sent, tmp_path, log=log)
    assert has_sent("lcg", tmp_path)
    assert load_sent("lcg", tmp_path, log=log) == sent


def test_a_record_of_another_session_is_rejected(tmp_path: Path, log: Logger) -> None:
    # Property: a file must describe the session it is named after.
    save_sent(Sent("lcg", (b"a",), (0,)), tmp_path, log=log)
    (tmp_path / "sent-lfsr.json").write_bytes((tmp_path / "sent-lcg.json").read_bytes())
    with pytest.raises(KeyStoreError, match="make lfsr"):
        load_sent("lfsr", tmp_path, log=log)


def test_a_missing_record_names_the_step(tmp_path: Path, log: Logger) -> None:
    # Property: absence tells the reader which step to run.
    with pytest.raises(KeyStoreError, match="make control"):
        load_sent("control", tmp_path, log=log)
