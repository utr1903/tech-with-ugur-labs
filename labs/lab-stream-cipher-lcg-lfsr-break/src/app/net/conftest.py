"""Fixtures that stand up the relay and the receiver over loopback.

Each server runs in a daemon thread on an ephemeral port, so tests need
no fixed ports and no sleeps: the port is listening before the thread
starts, and connections simply queue until the server accepts them.
"""

from __future__ import annotations

import random
import socket
import threading
from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path

import pytest

from app.keys.draw import draw_keys
from app.keys.scenario import draw_scenario
from app.keys.store import Sent, save_key, save_sent, wire_key_name
from app.keystream.generator import GeneratorKey
from app.logging_setup import Logger
from app.net import bob, connect, wire
from app.net.capture import Captured
from app.net.channel_types import Channel, Serve
from app.net.encrypt import encrypt_session
from app.net.listener import accept_loop, open_listener, stop_listener
from app.net.sessions import SESSIONS

# Messages per session: enough for a test to send only a part of them.
_MESSAGES = 8


@pytest.fixture(autouse=True)
def _short_connect_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keeps tests of dead peers fast: the real deadline is seconds long."""
    monkeypatch.setattr(connect, "CONNECT_DEADLINE", 0.3)


def _store_session(
    session: str, key: GeneratorKey, keys_dir: Path, log: Logger
) -> tuple[Captured, ...]:
    """Stores the session's key and sent record; returns its encrypted frames."""
    # A generator seeded by the session name keeps the messages
    # repeatable; they only have to look like text of varying length.
    rng = random.Random(f"messages:{session}")
    messages = tuple(rng.randbytes(rng.randint(20, 60)) for _ in range(_MESSAGES))
    encrypted = encrypt_session(key, 0, messages)
    save_key(wire_key_name(session), key, keys_dir, log=log)
    offsets = tuple(f.offset for f in encrypted.frames)
    save_sent(Sent(session, messages, offsets), keys_dir, log=log)
    return encrypted.frames


@pytest.fixture
def serve(silent_log: Logger) -> Iterator[Serve]:
    """Starts a session handler on an ephemeral port and returns the port."""
    # Server threads log at moments no test controls, so they get the
    # silent logger: none of their lines can reach a test's output.
    listeners: list[socket.socket] = []

    def start(handle: Callable[[socket.socket], None]) -> int:
        """Serves `handle` in a daemon thread and returns its port."""
        listener = open_listener(0)
        listeners.append(listener)
        thread = threading.Thread(
            target=accept_loop,
            args=(listener, handle),
            kwargs={"log": silent_log},
        )
        # Daemon: a server blocked in accept must not keep pytest alive.
        thread.daemon = True
        thread.start()
        return int(listener.getsockname()[1])

    yield start
    for listener in listeners:
        stop_listener(listener)


@pytest.fixture
def channel(serve: Serve, tmp_path: Path, silent_log: Logger) -> Channel:
    """A relay forwarding to a receiver, with frames to send per session."""
    # Real keys from a repeatable stream (never the operating system's),
    # so bob can decrypt what the tests send.
    keys_dir = tmp_path / "keys"
    keys = draw_keys(draw_scenario(1), random.Random("channel-keys").randbytes)
    frames = {
        s: _store_session(s, keys[wire_key_name(s)], keys_dir, silent_log)
        for s in SESSIONS
    }
    # Both handlers run in server threads, so both log to the silent logger.
    bob_port = serve(partial(bob.handle_session, keys_dir=keys_dir, log=silent_log))
    capture_dir = tmp_path / "capture"
    wire_port = serve(
        partial(
            wire.handle_session,
            upstream_host="127.0.0.1",
            upstream_port=bob_port,
            capture_dir=capture_dir,
            log=silent_log,
        )
    )
    return Channel(wire_port, capture_dir, keys_dir, frames)
