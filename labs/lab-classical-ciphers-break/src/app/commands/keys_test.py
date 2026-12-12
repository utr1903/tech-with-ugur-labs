"""Checks for the keys step."""

from __future__ import annotations

import pytest

from app.commands.conftest import Invoke
from app.keys.generate import generate_keys
from app.keys.store import load_keys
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
