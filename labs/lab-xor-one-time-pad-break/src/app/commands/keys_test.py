"""Checks for the keys step."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.keys.generate import generate_keys
from app.keys.store import load_keys
from app.logging_setup import Logger
from app.settings import Settings


def test_keys_command_writes_keys_for_seed(
    settings: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the stored keys are those of the seed; no key and no claim of clearing.
    assert invoke(settings, "keys", "--seed", "5") == 0
    keys = load_keys(settings.keys_dir, log=log)
    assert keys == generate_keys(5)
    out = capsys.readouterr().out
    assert str(keys.vigenere) not in out
    assert "seed 5" in out
    # The reader is told who can read the key store, the verifier included.
    assert "the vault and the verifier, never by eve or the wire" in out
    # The command only draws keys; clearing old state is the Make target's job.
    assert "cleared" not in out
