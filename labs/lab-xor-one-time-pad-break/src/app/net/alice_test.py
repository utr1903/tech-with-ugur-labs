"""Checks for the sender: it frames the session and reads the receipt."""

from __future__ import annotations

import socket
import struct

import pytest

from app.errors import FrameError
from app.logging_setup import Logger
from app.net.alice import Receipt, send_session
from app.net.capture import Captured
from app.net.channel_types import Serve
from app.net.frames import open_streams, read_frame, write_frame
from app.net.listener import open_listener

_HOST = "127.0.0.1"
_ONE = (Captured(0, b"\x00\x0a"),)


def _reply_with(serve: Serve, reply: bytes | None) -> int:
    """Starts a server that reads a whole session and answers `reply`."""

    def handle(connection: socket.socket) -> None:
        """Reads every frame of the session, then sends the reply."""
        stream, replies = open_streams(connection)
        while read_frame(stream) is not None:
            pass
        if reply is not None:
            write_frame(replies, reply)

    return serve(handle)


def test_sender_returns_the_receipt(serve: Serve, log: Logger) -> None:
    # Property: the receipt frame becomes a Receipt with both counts.
    port = _reply_with(serve, b'{"received": 3, "matched": 2}')
    frames = (Captured(0, b"a"), Captured(1, b"b"), Captured(2, b"c"))
    receipt = send_session("otp", frames, host=_HOST, port=port, log=log)
    assert receipt == Receipt(3, 2)


def test_sender_half_closes_and_sends_offset_then_ciphertext(
    serve: Serve, log: Logger
) -> None:
    # Property: hello, then one frame per message (offset, ciphertext), then the end.
    seen: list[bytes] = []

    def handle(connection: socket.socket) -> None:
        """Records every frame it reads, then sends a receipt."""
        stream, replies = open_streams(connection)
        while (frame := read_frame(stream)) is not None:
            seen.append(frame)
        write_frame(replies, b'{"received": 2, "matched": 2}')

    port = serve(handle)
    frames = (Captured(0, b"AB"), Captured(2, b"\x00\x0a"))
    send_session("otp", frames, host=_HOST, port=port, log=log)
    assert seen == [
        b'{"session": "otp"}',
        b"\x00\x00\x00\x00AB",
        b"\x00\x00\x00\x02\x00\x0a",
    ]


def test_missing_receipt_raises(serve: Serve, log: Logger) -> None:
    # Property: a peer that hangs up without a receipt is a FrameError.
    port = _reply_with(serve, None)
    with pytest.raises(FrameError):
        send_session("otp", _ONE, host=_HOST, port=port, log=log)


def test_malformed_receipt_raises(serve: Serve, log: Logger) -> None:
    # Property: a receipt that is not the agreed JSON is a FrameError.
    port = _reply_with(serve, b"thanks")
    with pytest.raises(FrameError):
        send_session("restart", _ONE, host=_HOST, port=port, log=log)


def test_sender_refuses_an_unknown_session(log: Logger) -> None:
    # Property: the session is checked before any connection is made.
    with pytest.raises(FrameError):
        send_session("repeat", _ONE, host=_HOST, port=1, log=log)


def test_sender_refuses_an_empty_ciphertext(log: Logger) -> None:
    # Property: a frame with nothing to carry never goes on the wire.
    with pytest.raises(FrameError):
        send_session("otp", (Captured(0, b""),), host=_HOST, port=1, log=log)


def test_connection_reset_before_the_receipt_raises(serve: Serve, log: Logger) -> None:
    # Property: a TCP reset (not a clean close) is still a FrameError.
    def handle(connection: socket.socket) -> None:
        """Reads the hello, then resets the connection."""
        read_frame(connection.makefile("rb"))
        # SO_LINGER with a zero timeout makes close() send RST, not FIN.
        connection.setsockopt(
            socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)
        )
        connection.close()

    port = serve(handle)
    with pytest.raises(FrameError, match="before a receipt"):
        send_session("otp", _ONE, host=_HOST, port=port, log=log)


def test_refused_connection_raises_a_frame_error(log: Logger) -> None:
    # Property: nothing listening is reported as a dropped channel.
    dead = open_listener(0)
    port = int(dead.getsockname()[1])
    dead.close()
    with pytest.raises(FrameError, match="is the relay running"):
        send_session("otp", _ONE, host=_HOST, port=port, log=log)
