"""Checks for the receiver: it reads each session and answers with a receipt."""

from __future__ import annotations

import socket
from functools import partial
from pathlib import Path

import pytest

from app.logging_setup import Logger
from app.net import bob
from app.net.alice import Receipt, send_session
from app.net.capture import Captured
from app.net.channel_types import Channel, Serve
from app.net.frames import open_streams, read_frame, write_frame
from app.net.sessions import SESSIONS

_HOST = "127.0.0.1"


def _send(
    channel: Channel, session: str, frames: tuple[Captured, ...], log: Logger
) -> Receipt:
    """Sends `frames` as one session through the channel's relay."""
    return send_session(session, frames, host=_HOST, port=channel.wire_port, log=log)


@pytest.mark.parametrize("session", SESSIONS)
def test_receiver_matches_every_message(
    channel: Channel, session: str, log: Logger
) -> None:
    # Property: with the session's key bob decrypts every message to what was sent.
    frames = channel.frames[session]
    assert _send(channel, session, frames, log) == Receipt(len(frames), len(frames))


def test_receiver_does_not_match_a_flipped_ciphertext(
    channel: Channel, log: Logger
) -> None:
    # Property: a message changed on the way decrypts to something else.
    frames = list(channel.frames["lcg"])
    first = frames[0]
    frames[0] = Captured(
        first.offset, bytes([first.ciphertext[0] ^ 1]) + first.ciphertext[1:]
    )
    receipt = _send(channel, "lcg", tuple(frames), log)
    assert receipt == Receipt(len(frames), len(frames) - 1)


def test_receiver_counts_only_the_messages_that_came(
    channel: Channel, log: Logger
) -> None:
    # Property: a shorter session gives a smaller count, not a stale one.
    few = channel.frames["lfsr"][:3]
    assert _send(channel, "lfsr", few, log) == Receipt(3, 3)


def test_receiver_survives_a_session_with_a_bad_frame(
    serve: Serve, channel: Channel, log: Logger, silent_log: Logger
) -> None:
    # Property: a frame without an offset fails that session only.
    port = serve(partial(bob.handle_session, keys_dir=channel.keys_dir, log=silent_log))
    with socket.create_connection((_HOST, port), timeout=5) as sock:
        stream = sock.makefile("wb")
        write_frame(stream, b'{"session": "lcg"}')
        write_frame(stream, b"\x00\x00")
        stream.flush()
    frames = channel.frames["control"]
    receipt = send_session("control", frames, host=_HOST, port=port, log=log)
    assert receipt == Receipt(len(frames), len(frames))


def test_unknown_session_gets_no_receipt(
    serve: Serve, silent_log: Logger, tmp_path: Path
) -> None:
    # Property: a hello naming no wire session is answered with nothing.
    port = serve(partial(bob.handle_session, keys_dir=tmp_path, log=silent_log))
    with socket.create_connection((_HOST, port), timeout=5) as sock:
        incoming, outgoing = open_streams(sock)
        write_frame(outgoing, b'{"session": "repeat"}')
        sock.shutdown(socket.SHUT_WR)
        assert read_frame(incoming) is None


def test_receiver_skips_decrypting_a_forged_huge_offset(
    channel: Channel, log: Logger
) -> None:
    # Property: a frame whose offset differs from the record is unmatched
    # at once, without stepping the generator to the offset.
    frames = list(channel.frames["lfsr"])
    frames[2] = Captured(2**32 - 2, frames[2].ciphertext)
    receipt = _send(channel, "lfsr", tuple(frames), log)
    assert receipt == Receipt(len(frames), len(frames) - 1)


def test_receiver_does_not_match_a_frame_of_the_wrong_length(
    channel: Channel, log: Logger
) -> None:
    # Property: a frame longer than the recorded message is unmatched.
    frames = list(channel.frames["control"])
    first = frames[0]
    frames[0] = Captured(first.offset, first.ciphertext + b"\x00")
    receipt = _send(channel, "control", tuple(frames), log)
    assert receipt == Receipt(len(frames), len(frames) - 1)
