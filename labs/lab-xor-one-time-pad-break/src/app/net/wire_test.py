"""Checks for the relay: it forwards, records ciphertext and survives."""

from __future__ import annotations

import json
import socket
from functools import partial
from pathlib import Path

import pytest

from app.errors import FrameError
from app.keys.messages import SESSIONS
from app.logging_setup import Logger
from app.net import wire
from app.net.alice import Receipt, send_session
from app.net.capture import Captured, read_capture
from app.net.channel_types import Channel, Serve
from app.net.frames import write_frame
from app.net.listener import open_listener

_HOST = "127.0.0.1"
_OTP_HELLO = b'{"session": "otp"}'


def _raw_session(port: int, frames: list[bytes], tail: bytes = b"") -> None:
    """Sends raw frames, then optional stray bytes, then hangs up."""
    with socket.create_connection((_HOST, port), timeout=5) as sock:
        stream = sock.makefile("wb")
        for frame in frames:
            write_frame(stream, frame)
        stream.write(tail)
        stream.flush()


def _send(
    channel: Channel, session: str, frames: tuple[Captured, ...], log: Logger
) -> Receipt:
    """Sends `frames` as one session through the channel's relay."""
    return send_session(session, frames, host=_HOST, port=channel.wire_port, log=log)


@pytest.mark.parametrize("session", SESSIONS)
def test_session_end_to_end(channel: Channel, session: str, log: Logger) -> None:
    # Property: bob matches every message, and the capture is exactly
    # the frames sent, offsets included.
    frames = channel.store.frames[session]
    assert _send(channel, session, frames, log) == Receipt(len(frames), len(frames))
    assert read_capture(channel.capture_dir, session) == frames


def test_capture_holds_no_plaintext_or_receipt(channel: Channel, log: Logger) -> None:
    # Property: the capture file carries offsets and ciphertext only.
    _send(channel, "restart", channel.store.frames["restart"], log)
    lines = (channel.capture_dir / "restart.jsonl").read_text().splitlines()
    assert len(lines) == len(channel.store.frames["restart"])
    assert all(set(json.loads(line)) == {"ciphertext", "offset"} for line in lines)
    text = "\n".join(lines)
    assert not any(m.hex() in text for m in channel.store.plaintexts["restart"])
    assert "received" not in text


def test_new_session_replaces_old_capture(channel: Channel, log: Logger) -> None:
    # Property: a second session of one name replaces its capture.
    frames = channel.store.frames["restart"]
    for batch in (frames, frames[:5]):
        _send(channel, "restart", batch, log)
    assert read_capture(channel.capture_dir, "restart") == frames[:5]


def test_captures_of_different_sessions_are_independent(
    channel: Channel, log: Logger
) -> None:
    # Property: starting one session leaves another's capture alone.
    for session in SESSIONS:
        _send(channel, session, channel.store.frames[session], log)
    assert read_capture(channel.capture_dir, "otp") == channel.store.frames["otp"]


def _good_session_works(channel: Channel, log: Logger) -> None:
    """Asserts that a normal session still succeeds on the relay."""
    frames = channel.store.frames["otp"]
    assert _send(channel, "otp", frames, log) == Receipt(len(frames), len(frames))


def test_relay_survives_a_broken_session(channel: Channel, log: Logger) -> None:
    # Property: a truncated frame ends that session only; the next one works.
    _raw_session(channel.wire_port, [_OTP_HELLO], tail=(10).to_bytes(4, "big") + b"abc")
    _good_session_works(channel, log)


def test_relay_survives_an_oversized_length(channel: Channel, log: Logger) -> None:
    # Property: an absurd length field is refused and the relay carries on.
    _raw_session(channel.wire_port, [_OTP_HELLO], tail=(2**31).to_bytes(4, "big"))
    _good_session_works(channel, log)


def test_relay_refuses_an_unknown_session(channel: Channel, log: Logger) -> None:
    # Property: a hello naming no wire session is dropped and writes nothing.
    _raw_session(channel.wire_port, [b'{"session": "repeat"}', b"\x00\x00\x00\x00a"])
    _good_session_works(channel, log)
    assert not (channel.capture_dir / "repeat.jsonl").exists()


def test_relay_refuses_a_frame_without_an_offset(channel: Channel, log: Logger) -> None:
    # Property: a message frame shorter than offset plus one byte is not
    # forwarded or recorded; the frames before it are.
    good = b"\x00\x00\x00\x07\x0a"
    _raw_session(channel.wire_port, [b'{"session": "restart"}', good, b"\x00\x00"])
    # The relay serves one session at a time, so once this one is done
    # the broken session has been fully handled.
    _good_session_works(channel, log)
    assert read_capture(channel.capture_dir, "restart") == (Captured(7, b"\x0a"),)


def test_sender_gets_an_error_when_the_receiver_is_down(
    serve: Serve, tmp_path: Path, log: Logger
) -> None:
    # Property: an unreachable upstream fails the session, not the relay.
    dead = open_listener(0)
    dead_port = int(dead.getsockname()[1])
    dead.close()
    port = serve(
        partial(
            wire.handle_session,
            upstream_host=_HOST,
            upstream_port=dead_port,
            capture_dir=tmp_path,
            log=log,
        )
    )
    with pytest.raises(FrameError):
        send_session("otp", (Captured(0, b"a"),), host=_HOST, port=port, log=log)
