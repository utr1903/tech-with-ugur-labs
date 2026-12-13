"""Checks for the send step under both wire sessions."""

from __future__ import annotations

import pytest

from app.commands import send
from app.commands.invoke import Invoke
from app.keys.store import load_pad, load_sent, load_used
from app.logging_setup import Logger
from app.net.alice import Receipt
from app.net.capture import read_capture
from app.settings import Settings
from app.tuning import MESSAGE_COUNT, STRICT_PAD_BYTES


def test_otp_matches_every_message_and_refuses_the_next(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: offsets are consecutive and disjoint, their bytes total
    # the spent count, the refusal is recorded, and no pad byte is printed.
    invoke(live, "keys", "--seed", "3")
    capsys.readouterr()
    assert invoke(live, "send", "otp") == 0
    out = capsys.readouterr().out
    sent = load_sent("otp", live.keys_dir, log=log)
    ends = [o + len(m) for o, m in zip(sent.offsets, sent.messages, strict=True)]
    assert sent.offsets == (0, *ends[:-1])
    assert load_used(live.keys_dir, log=log) == ends[-1] == sum(map(len, sent.messages))
    assert sent.refusal is not None
    n = len(sent.messages)
    assert f"received {n}, matched {n}" in out
    assert f"needs {sent.refusal.needed} bytes" in out
    assert f"{sent.refusal.left} are left" in out
    pad = load_pad("otp-wire", live.keys_dir, log=log)
    assert not any(pad[o : o + 8].hex() in out for o in sent.offsets)


def _session_files(settings: Settings) -> tuple[bytes, bytes, bytes]:
    """Returns the capture, the sent record and the used offset as stored."""
    return (
        (settings.capture_dir / "otp.jsonl").read_bytes(),
        (settings.keys_dir / "sent-otp.json").read_bytes(),
        (settings.keys_dir / "used.json").read_bytes(),
    )


def _never(*_args: object, **_kwargs: object) -> Receipt:
    """Fails the test if alice opens a session."""
    raise AssertionError


def test_otp_rerun_sends_nothing_and_keeps_the_session(
    live: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: once a session went out under this pad, every rerun exits
    # 0, names `make keys`, dials nobody and changes no stored byte.
    invoke(live, "keys", "--seed", "3")
    assert invoke(live, "send", "otp") == 0
    before = _session_files(live)
    monkeypatch.setattr(send, "send_session", _never)
    for _ in range(3):
        capsys.readouterr()
        assert invoke(live, "send", "otp") == 0
        out = capsys.readouterr().out
        assert "nothing sent" in out and "make keys" in out
        assert _session_files(live) == before


def test_otp_rerun_sends_nothing_even_when_message_1_would_fit(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: on seed 8 the bytes left would hold message 1 again, and
    # still the second run sends nothing, so the judged session survives.
    invoke(live, "keys", "--seed", "8")
    assert invoke(live, "send", "otp") == 0
    first = load_sent("otp", live.keys_dir, log=log).messages[0]
    assert STRICT_PAD_BYTES - load_used(live.keys_dir, log=log) >= len(first)
    before = _session_files(live)
    monkeypatch.setattr(send, "send_session", _never)
    capsys.readouterr()
    assert invoke(live, "send", "otp") == 0
    assert "nothing sent" in capsys.readouterr().out
    assert _session_files(live) == before


def test_otp_on_a_spent_pad_opens_no_session(
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: with the whole pad spent, alice never dials the wire.
    invoke(settings, "keys", "--seed", "3")
    (settings.keys_dir / "used.json").write_text(f'{{"used": {STRICT_PAD_BYTES}}}')
    monkeypatch.setattr(send, "send_session", _never)
    capsys.readouterr()
    assert invoke(settings, "send", "otp") == 0
    out = capsys.readouterr().out
    assert f"{STRICT_PAD_BYTES} of {STRICT_PAD_BYTES} bytes used, 0 left" in out
    assert not (settings.keys_dir / "sent-otp.json").exists()


def test_otp_with_an_offset_past_the_pad_never_says_negative(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a stored offset beyond the pad is reported as 0 bytes left.
    invoke(settings, "keys", "--seed", "3")
    (settings.keys_dir / "used.json").write_text(f'{{"used": {STRICT_PAD_BYTES + 5}}}')
    capsys.readouterr()
    assert invoke(settings, "send", "otp") == 0
    out = capsys.readouterr().out
    assert "bytes used, 0 left" in out
    assert "-5" not in out


def test_restart_starts_every_message_at_offset_zero(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: twenty messages, every offset 0, all matched, no refusal.
    invoke(live, "keys", "--seed", "3")
    capsys.readouterr()
    assert invoke(live, "send", "restart") == 0
    out = capsys.readouterr().out
    sent = load_sent("restart", live.keys_dir, log=log)
    assert sent.offsets == (0,) * MESSAGE_COUNT and sent.refusal is None
    assert {c.offset for c in read_capture(live.capture_dir, "restart")} == {0}
    assert f"received {MESSAGE_COUNT}, matched {MESSAGE_COUNT}" in out


def test_send_without_keys_names_the_keys_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: no keys is one reader line naming `make keys`, exit code 1.
    assert invoke(settings, "send", "otp") == 1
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
    assert invoke(live, "send", "restart") == 1
    out = capsys.readouterr().out
    assert "received 20, matched 19" in out
    assert "The command 'send' failed: bob matched 19 of 20 messages sent" in out
