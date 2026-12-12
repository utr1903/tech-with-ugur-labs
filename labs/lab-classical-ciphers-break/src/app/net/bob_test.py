"""Checks for the receiver: it decrypts with the shared keys and counts."""

from __future__ import annotations

from functools import partial
from pathlib import Path

import pytest

from app.errors import FrameError
from app.keys.generate import generate_keys
from app.keys.store import save_keys
from app.logging_setup import Logger
from app.net import bob
from app.net.alice import Receipt, send_session
from app.net.channel_types import Channel, Serve

_HOST = "127.0.0.1"


def test_receiver_reports_mismatch_with_wrong_key(
    channel: Channel, log: Logger
) -> None:
    # Property: decrypting under a different key matches no message.
    save_keys(generate_keys(99), channel.store.directory, log=log)
    receipt = send_session(
        "substitution",
        channel.store.ciphertexts["substitution"],
        host=_HOST,
        port=channel.wire_port,
        log=log,
    )
    assert receipt == Receipt(20, 0)


def test_extra_messages_count_as_received_not_matched(
    channel: Channel, log: Logger
) -> None:
    # Property: messages beyond the sent record are received, never matched.
    extra = (*channel.store.ciphertexts["caesar"], "ABC", "DEF")
    receipt = send_session("caesar", extra, host=_HOST, port=channel.wire_port, log=log)
    assert receipt == Receipt(22, 20)


def test_missing_messages_count_as_not_matched(channel: Channel, log: Logger) -> None:
    # Property: fewer messages than were sent match only those that came.
    few = channel.store.ciphertexts["vigenere"][:5]
    receipt = send_session("vigenere", few, host=_HOST, port=channel.wire_port, log=log)
    assert receipt == Receipt(5, 5)


def test_receiver_reloads_the_store_for_every_session(
    channel: Channel, log: Logger
) -> None:
    # Property: keys changed between sessions are picked up afresh.
    ciphertexts = channel.store.ciphertexts["substitution"]
    port = channel.wire_port
    first = send_session("substitution", ciphertexts, host=_HOST, port=port, log=log)
    save_keys(generate_keys(99), channel.store.directory, log=log)
    second = send_session("substitution", ciphertexts, host=_HOST, port=port, log=log)
    assert (first.matched, second.matched) == (20, 0)


def test_missing_key_store_fails_the_session_not_the_receiver(
    serve: Serve, tmp_path: Path, log: Logger
) -> None:
    # Property: with no key store the sender gets an error and the
    # receiver keeps accepting connections.
    port = serve(partial(bob.handle_session, keys_dir=tmp_path / "none", log=log))
    for _ in range(2):
        with pytest.raises(FrameError):
            send_session("caesar", ("ABC",), host=_HOST, port=port, log=log)
