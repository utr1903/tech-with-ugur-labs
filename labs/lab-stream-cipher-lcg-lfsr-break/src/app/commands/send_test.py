"""Checks for the send step under every wire session."""

from __future__ import annotations

import json

import pytest

from app.commands import send
from app.commands.invoke import Invoke
from app.keys.store import load_key, load_sent, load_used, wire_key_name
from app.logging_setup import Logger
from app.net.alice import Receipt
from app.net.capture import read_capture
from app.net.format import HEADER
from app.net.sessions import SESSIONS
from app.settings import Settings
from app.tuning import MESSAGE_COUNT, PERIOD_BOUND_WORDS


def _session_files(settings: Settings, session: str) -> tuple[bytes, bytes, bytes]:
    """Returns the capture, the sent record and the used offsets as stored."""
    return (
        (settings.capture_dir / f"{session}.jsonl").read_bytes(),
        (settings.keys_dir / f"sent-{session}.json").read_bytes(),
        (settings.keys_dir / "used.json").read_bytes(),
    )


@pytest.mark.parametrize("session", SESSIONS)
def test_every_session_is_opened_by_bob(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    session: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: offsets are consecutive from 0, bob opens all messages,
    # the used offset is the last end, and no keystream byte is printed.
    invoke(live, "keys", "--seed", "3")
    capsys.readouterr()
    assert invoke(live, "send", session) == 0
    out = capsys.readouterr().out
    sent = load_sent(session, live.keys_dir, log=log)
    ends = [o + len(m) for o, m in zip(sent.offsets, sent.messages, strict=True)]
    assert sent.offsets == (0, *ends[:-1])
    assert load_used(wire_key_name(session), live.keys_dir, log=log) == ends[-1]
    assert f"bob opened {MESSAGE_COUNT} of {MESSAGE_COUNT} messages" in out
    assert f"keystream bytes used so far: {ends[-1]}" in out
    assert "starts where the previous one ended: yes" in out
    assert "continues at" not in out
    assert "\\n" in out and "From: alice" in out
    # No message body (the bytes after the header) and no field of the key.
    assert not any(m[len(HEADER) :][:30].decode() in out for m in sent.messages)
    key = load_key(wire_key_name(session), live.keys_dir, log=log)
    assert not [f for f in map(str, vars(key).values()) if len(f) > 3 and f in out]


@pytest.mark.parametrize("session", SESSIONS)
def test_capture_holds_ciphertext_not_plaintext(
    live: Settings, invoke: Invoke, log: Logger, session: str
) -> None:
    # Property: the wire's record differs from every message at every position.
    invoke(live, "keys", "--seed", "3")
    assert invoke(live, "send", session) == 0
    sent = load_sent(session, live.keys_dir, log=log)
    frames = read_capture(live.capture_dir, session)
    for frame, message in zip(frames, sent.messages, strict=True):
        assert len(frame.ciphertext) == len(message)
        assert frame.ciphertext != message
        # Bytes that equal the plaintext's at their position are chance
        # alone (about 1 in 256), far from the whole header.
        same = sum(c == m for c, m in zip(frame.ciphertext, message, strict=True))
        assert same < len(message) // 4


def test_rerun_continues_under_the_next_keystream_bytes(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a second send starts at the first one's end, replaces the
    # capture and the sent record, and bob still opens every message.
    invoke(live, "keys", "--seed", "3")
    assert invoke(live, "send", "lcg") == 0
    first = load_sent("lcg", live.keys_dir, log=log)
    end = load_used(wire_key_name("lcg"), live.keys_dir, log=log)
    capsys.readouterr()
    assert invoke(live, "send", "lcg") == 0
    out = capsys.readouterr().out
    second = load_sent("lcg", live.keys_dir, log=log)
    assert second.messages == first.messages
    assert second.offsets[0] == end
    assert [f.offset for f in read_capture(live.capture_dir, "lcg")] == list(
        second.offsets
    )
    assert f"continues at keystream byte {end}; nothing starts again" in out
    assert f"bob opened {MESSAGE_COUNT} of {MESSAGE_COUNT} messages" in out
    assert "starts where the previous one ended: yes" in out


def test_send_without_keys_names_the_keys_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: no keys is one reader line naming `make keys`, exit code 1.
    assert invoke(settings, "send", "lcg") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert "make keys" in lines[0]


def test_used_up_checked_keystream_sends_nothing(
    live: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a secret-modulus key at its bound gives one line naming
    # `make keys`, exit code 1, no connection and no stored byte changed.
    invoke(live, "keys", "--seed", "3")
    assert invoke(live, "send", "lcg-secret") == 0
    used = json.loads((live.keys_dir / "used.json").read_text())
    used["lcg-secret-wire"] = PERIOD_BOUND_WORDS * 4 - 10
    (live.keys_dir / "used.json").write_text(json.dumps(used))
    before = _session_files(live, "lcg-secret")

    def never(*_args: object, **_kwargs: object) -> Receipt:
        """Fails the test if alice opens a session."""
        raise AssertionError

    monkeypatch.setattr(send, "send_session", never)
    capsys.readouterr()
    assert invoke(live, "send", "lcg-secret") == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "make keys" in lines[0]
    assert _session_files(live, "lcg-secret") == before


def test_send_fails_when_bob_opens_too_few(
    live: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: too few matches end in exit code 1 and a reader line, after the table.
    invoke(live, "keys", "--seed", "3")
    monkeypatch.setattr(
        send,
        "send_session",
        lambda *_a, **_k: Receipt(MESSAGE_COUNT, MESSAGE_COUNT - 1),
    )
    capsys.readouterr()
    assert invoke(live, "send", "lfsr") == 1
    out = capsys.readouterr().out
    assert f"bob opened {MESSAGE_COUNT - 1} of {MESSAGE_COUNT} messages" in out
    assert f"failed: bob matched {MESSAGE_COUNT - 1} of {MESSAGE_COUNT}" in out
