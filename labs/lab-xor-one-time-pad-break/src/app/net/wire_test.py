"""Checks for the relay: it forwards, records ciphertext and survives."""

from __future__ import annotations

import json
import socket
from functools import partial
from pathlib import Path

import pytest

from app.errors import FrameError
from app.logging_setup import Logger
from app.net import wire
from app.net.alice import Receipt, send_session
from app.net.capture import read_capture
from app.net.channel_types import Channel, Serve
from app.net.frames import write_frame
from app.net.listener import open_listener
from app.net.protocol import CIPHERS

_HOST = "127.0.0.1"


def _raw_session(port: int, frames: list[bytes], tail: bytes = b"") -> None:
    """Sends raw frames, then optional stray bytes, then hangs up."""
    with socket.create_connection((_HOST, port), timeout=5) as sock:
        stream = sock.makefile("wb")
        for frame in frames:
            write_frame(stream, frame)
        stream.write(tail)
        stream.flush()


@pytest.mark.parametrize("cipher", CIPHERS)
def test_session_end_to_end(channel: Channel, cipher: str, log: Logger) -> None:
    # Property: all 20 messages arrive and match, and the capture is
    # exactly the 20 ciphertexts.
    ciphertexts = channel.store.ciphertexts[cipher]
    receipt = send_session(
        cipher, ciphertexts, host=_HOST, port=channel.wire_port, log=log
    )
    assert receipt == Receipt(20, 20)
    assert read_capture(channel.capture_dir, cipher) == ciphertexts


def test_capture_holds_no_plaintext_keys_or_receipt(
    channel: Channel, log: Logger
) -> None:
    # Property: the capture file carries ciphertext only.
    cipher = "vigenere"
    send_session(
        cipher,
        channel.store.ciphertexts[cipher],
        host=_HOST,
        port=channel.wire_port,
        log=log,
    )
    lines = (channel.capture_dir / f"{cipher}.jsonl").read_text().splitlines()
    assert len(lines) == 20
    assert all(set(json.loads(line)) == {"ciphertext"} for line in lines)
    text = "\n".join(lines)
    assert not any(plain in text for plain in channel.store.plaintexts)
    assert "received" not in text


def test_new_session_replaces_old_capture(channel: Channel, log: Logger) -> None:
    # Property: a second session of a cipher replaces its capture.
    ciphertexts = channel.store.ciphertexts["caesar"]
    for batch in (ciphertexts, ciphertexts[:5]):
        send_session("caesar", batch, host=_HOST, port=channel.wire_port, log=log)
    assert read_capture(channel.capture_dir, "caesar") == ciphertexts[:5]


def test_captures_of_different_ciphers_are_independent(
    channel: Channel, log: Logger
) -> None:
    # Property: starting one cipher's session leaves another's capture alone.
    for cipher in ("caesar", "vigenere"):
        send_session(
            cipher,
            channel.store.ciphertexts[cipher],
            host=_HOST,
            port=channel.wire_port,
            log=log,
        )
    assert (
        read_capture(channel.capture_dir, "caesar")
        == (channel.store.ciphertexts["caesar"])
    )


def _good_session_works(channel: Channel, log: Logger) -> None:
    """Asserts that a normal session still succeeds on the relay."""
    ciphertexts = channel.store.ciphertexts["caesar"]
    receipt = send_session(
        "caesar", ciphertexts, host=_HOST, port=channel.wire_port, log=log
    )
    assert receipt == Receipt(20, 20)


def test_relay_survives_a_broken_session(channel: Channel, log: Logger) -> None:
    # Property: a truncated frame ends that session only; the next one works.
    hello = json.dumps({"cipher": "caesar"}).encode()
    _raw_session(channel.wire_port, [hello], tail=(10).to_bytes(4, "big") + b"abc")
    _good_session_works(channel, log)


def test_relay_survives_an_oversized_length(channel: Channel, log: Logger) -> None:
    # Property: an absurd length field is refused and the relay carries on.
    hello = json.dumps({"cipher": "caesar"}).encode()
    _raw_session(channel.wire_port, [hello], tail=(2**31).to_bytes(4, "big"))
    _good_session_works(channel, log)


def test_relay_refuses_an_unknown_cipher(channel: Channel, log: Logger) -> None:
    # Property: a hello naming no known cipher is dropped and writes nothing.
    _raw_session(channel.wire_port, [b'{"cipher": "rot13"}', b"ABC"])
    _good_session_works(channel, log)
    assert not (channel.capture_dir / "rot13.jsonl").exists()


def test_relay_refuses_a_message_with_other_characters(
    channel: Channel, log: Logger
) -> None:
    # Property: a message frame that is not A-Z is not forwarded or recorded.
    hello = json.dumps({"cipher": "caesar"}).encode()
    _raw_session(channel.wire_port, [hello, b"ABC", b"abc"])
    # The relay serves one session at a time, so once this one is done
    # the broken session has been fully handled.
    ciphertexts = channel.store.ciphertexts["vigenere"]
    send_session("vigenere", ciphertexts, host=_HOST, port=channel.wire_port, log=log)
    assert read_capture(channel.capture_dir, "caesar") == ("ABC",)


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
        send_session("caesar", ("ABC",), host=_HOST, port=port, log=log)
