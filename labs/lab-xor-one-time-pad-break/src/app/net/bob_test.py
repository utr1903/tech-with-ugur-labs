"""Checks for the receiver: it decrypts with the session's pad and counts."""

from __future__ import annotations

from functools import partial
from pathlib import Path

import pytest

from app.errors import FrameError
from app.keys.store import save_pad
from app.logging_setup import Logger
from app.net import bob
from app.net.alice import Receipt, send_session
from app.net.capture import Captured
from app.net.channel_types import Channel, Serve

_HOST = "127.0.0.1"


def _send(
    channel: Channel, session: str, frames: tuple[Captured, ...], log: Logger
) -> Receipt:
    """Sends `frames` as one session through the channel's relay."""
    return send_session(session, frames, host=_HOST, port=channel.wire_port, log=log)


def test_receiver_matches_nothing_under_another_pad(
    channel: Channel, log: Logger
) -> None:
    # Property: decrypting under a different pad matches no message.
    pad = channel.store.pads["restart-wire"]
    save_pad(
        "restart-wire", bytes(b ^ 1 for b in pad), channel.store.directory, log=log
    )
    frames = channel.store.frames["restart"]
    assert _send(channel, "restart", frames, log) == Receipt(len(frames), 0)


def test_receiver_reads_the_offset_from_the_frame(
    channel: Channel, log: Logger
) -> None:
    # Property: the same ciphertext under a wrong offset no longer matches.
    first, *rest = channel.store.frames["otp"]
    moved = (Captured(first.offset + 1, first.ciphertext), *rest)
    assert _send(channel, "otp", moved, log) == Receipt(len(moved), len(rest))


def test_extra_messages_count_as_received_not_matched(
    channel: Channel, log: Logger
) -> None:
    # Property: messages beyond the sent record are received, never matched.
    frames = channel.store.frames["restart"]
    extra = (*frames, Captured(0, b"abc"))
    assert _send(channel, "restart", extra, log) == Receipt(len(extra), len(frames))


def test_missing_messages_count_as_not_matched(channel: Channel, log: Logger) -> None:
    # Property: fewer messages than were sent match only those that came.
    few = channel.store.frames["otp"][:5]
    assert _send(channel, "otp", few, log) == Receipt(5, 5)


def test_offset_beyond_the_pad_fails_the_session(channel: Channel, log: Logger) -> None:
    # Property: a frame reaching past the pad's end is refused, not decrypted short.
    beyond = (Captured(len(channel.store.pads["otp-wire"]) - 1, b"ab"),)
    with pytest.raises(FrameError):
        _send(channel, "otp", beyond, log)


def test_receiver_reloads_the_store_for_every_session(
    channel: Channel, log: Logger
) -> None:
    # Property: a pad changed between sessions is picked up afresh.
    frames = channel.store.frames["restart"]
    first = _send(channel, "restart", frames, log)
    save_pad("restart-wire", bytes(240), channel.store.directory, log=log)
    second = _send(channel, "restart", frames, log)
    assert (first.matched, second.matched) == (len(frames), 0)


def test_missing_key_store_fails_the_session_not_the_receiver(
    serve: Serve, tmp_path: Path, log: Logger
) -> None:
    # Property: with no key store the sender gets an error and the
    # receiver keeps accepting connections.
    port = serve(partial(bob.handle_session, keys_dir=tmp_path / "none", log=log))
    for _ in range(2):
        with pytest.raises(FrameError):
            send_session("otp", (Captured(0, b"a"),), host=_HOST, port=port, log=log)
