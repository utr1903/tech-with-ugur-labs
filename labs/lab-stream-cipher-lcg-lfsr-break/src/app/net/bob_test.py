"""Checks for the receiver: it reads each session and answers with a receipt."""

from __future__ import annotations

import socket
from functools import partial

from app.logging_setup import Logger
from app.net import bob
from app.net.alice import Receipt, send_session
from app.net.capture import Captured
from app.net.channel_types import Channel, Serve
from app.net.frames import open_streams, read_frame, write_frame

_HOST = "127.0.0.1"


def _send(
    channel: Channel, session: str, frames: tuple[Captured, ...], log: Logger
) -> Receipt:
    """Sends `frames` as one session through the channel's relay."""
    return send_session(session, frames, host=_HOST, port=channel.wire_port, log=log)


def test_receiver_counts_every_message_and_matches_none(
    channel: Channel, log: Logger
) -> None:
    # Property: without a key every message is received and none matched.
    frames = channel.frames["lcg"]
    assert _send(channel, "lcg", frames, log) == Receipt(len(frames), 0)


def test_receiver_counts_only_the_messages_that_came(
    channel: Channel, log: Logger
) -> None:
    # Property: a shorter session gives a smaller count, not a stale one.
    few = channel.frames["lfsr"][:3]
    assert _send(channel, "lfsr", few, log) == Receipt(3, 0)


def test_receiver_survives_a_session_with_a_bad_frame(
    serve: Serve, channel: Channel, log: Logger, silent_log: Logger
) -> None:
    # Property: a frame without an offset fails that session only.
    port = serve(partial(bob.handle_session, log=silent_log))
    with socket.create_connection((_HOST, port), timeout=5) as sock:
        stream = sock.makefile("wb")
        write_frame(stream, b'{"session": "lcg"}')
        write_frame(stream, b"\x00\x00")
        stream.flush()
    frames = channel.frames["control"]
    receipt = send_session("control", frames, host=_HOST, port=port, log=log)
    assert receipt == Receipt(len(frames), 0)


def test_unknown_session_gets_no_receipt(serve: Serve, silent_log: Logger) -> None:
    # Property: a hello naming no wire session is answered with nothing.
    port = serve(partial(bob.handle_session, log=silent_log))
    with socket.create_connection((_HOST, port), timeout=5) as sock:
        incoming, outgoing = open_streams(sock)
        write_frame(outgoing, b'{"session": "repeat"}')
        sock.shutdown(socket.SHUT_WR)
        assert read_frame(incoming) is None
