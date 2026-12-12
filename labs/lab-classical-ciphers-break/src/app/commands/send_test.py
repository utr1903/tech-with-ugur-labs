"""Checks for the send step."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from app.commands import send
from app.commands.invoke import Invoke
from app.keys.generate import generate_keys
from app.keys.store import load_sent
from app.logging_setup import Logger
from app.net.alice import Receipt
from app.settings import Settings
from app.tuning import CONTROL_LETTERS, MESSAGE_COUNT


def test_send_prints_receipt_and_never_a_key(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: every message matches at bob, and the output shows no key.
    invoke(live, "keys", "--seed", "3")
    capsys.readouterr()
    assert invoke(live, "send", "vigenere") == 0
    out = capsys.readouterr().out
    assert f"received {MESSAGE_COUNT}, matched {MESSAGE_COUNT}" in out
    key = generate_keys(3).vigenere
    assert " ".join(str(k) for k in key) not in out
    assert len(load_sent("vigenere", live.keys_dir, log=log).messages) == MESSAGE_COUNT


def test_send_control_uses_key_as_long_as_message(
    live: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: the control is one message under a one-time key of its own length.
    invoke(live, "keys", "--seed", "3")
    assert invoke(live, "send", "control") == 0
    sent = load_sent("control", live.keys_dir, log=log)
    assert len(sent.messages) == 1
    assert len(sent.messages[0]) == len(sent.key) == CONTROL_LETTERS


def test_send_without_keys_names_the_keys_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: no keys is one reader line naming `make keys`, exit code 1.
    assert invoke(settings, "send", "caesar") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert "make keys" in lines[0]


def test_send_fails_when_bob_matches_too_few(
    live: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: too few matches end in exit code 1 and a reader line, after the receipt.
    invoke(live, "keys", "--seed", "3")
    monkeypatch.setattr(send, "send_session", lambda *_a, **_k: Receipt(20, 19))
    capsys.readouterr()
    assert invoke(live, "send", "caesar") == 1
    out = capsys.readouterr().out
    assert "received 20, matched 19" in out
    assert "The command 'send' failed: bob matched 19 of 20 messages sent" in out
    assert "Traceback" not in out


def test_send_with_non_text_messages_file_exits_1(
    settings: Settings,
    invoke: Invoke,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a messages file that is not UTF-8 is one reader line, not a traceback.
    invoke(settings, "keys", "--seed", "3")
    bad = tmp_path / "messages.txt"
    bad.write_bytes(b"\xff\xfe\x00")
    broken = dataclasses.replace(settings, messages_file=bad)
    capsys.readouterr()
    assert invoke(broken, "send", "caesar") == 1
    out = capsys.readouterr().out
    assert "cannot read the messages" in out
    assert "Traceback" not in out
