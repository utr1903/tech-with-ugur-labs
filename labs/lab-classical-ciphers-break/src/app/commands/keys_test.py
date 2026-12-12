"""Checks for the keys step."""

from __future__ import annotations

import pytest

from app.commands.conftest import Invoke
from app.keys.generate import generate_keys
from app.keys.store import load_keys, save_sent
from app.logging_setup import Logger
from app.settings import Settings


def test_keys_command_writes_keys_for_seed(
    settings: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the stored keys are those of the seed, and no key is printed.
    assert invoke(settings, "keys", "--seed", "5") == 0
    keys = load_keys(settings.keys_dir, log=log)
    assert keys == generate_keys(5)
    out = capsys.readouterr().out
    assert str(keys.vigenere) not in out
    assert "seed 5" in out


def test_new_keys_discard_old_sent_records(
    settings: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: records made under the old keys do not survive new keys.
    invoke(settings, "keys", "--seed", "1")
    save_sent("caesar", ("AB",), (3,), settings.keys_dir, log=log)
    invoke(settings, "keys", "--seed", "2")
    assert not list(settings.keys_dir.glob("sent-*.json"))
