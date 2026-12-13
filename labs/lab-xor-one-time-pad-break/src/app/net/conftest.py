"""Fixtures that stand up the sender, relay and receiver over loopback.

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

from app.keys.messages import SESSIONS, read_source, select_messages
from app.keys.pads import draw_pads
from app.keys.scenario import draw_scenario
from app.keys.store import Sent, save_pad, save_sent
from app.logging_setup import Logger
from app.net import bob, connect, wire
from app.net.capture import Captured
from app.net.channel_types import Channel, Serve, Store
from app.net.encrypt import encrypt_restart, encrypt_strict
from app.net.listener import accept_loop, open_listener, stop_listener

_SEED = 11


@pytest.fixture(autouse=True)
def _short_connect_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keeps tests of dead peers fast: the real deadline is seconds long."""
    monkeypatch.setattr(connect, "CONNECT_DEADLINE", 0.3)


@pytest.fixture
def store(tmp_path: Path, log: Logger, messages_file: Path) -> Store:
    """A key store holding both wire pads and the sent record of each session."""
    # A seeded stand-in for the OS source keeps the fixture repeatable;
    # the sizes are the real ones, so `otp` refuses as it does live.
    pads = draw_pads(draw_scenario(_SEED), entropy=random.Random(_SEED).randbytes)
    directory = tmp_path / "keys"
    for name, pad in pads.items():
        save_pad(name, pad, directory, log=log)
    source = read_source(messages_file)
    plaintexts: dict[str, tuple[bytes, ...]] = {}
    frames: dict[str, tuple[Captured, ...]] = {}
    for session in SESSIONS:
        messages = select_messages(source, seed=_SEED, session=session)
        pad = pads[f"{session}-wire"]
        # The same encryption alice uses, so bob is judged against it.
        out = (
            encrypt_strict(pad, 0, messages)
            if session == "otp"
            else encrypt_restart(pad, messages)
        )
        offsets = tuple(f.offset for f in out.frames)
        save_sent(Sent(session, out.messages, offsets, out.refusal), directory, log=log)
        plaintexts[session] = out.messages
        frames[session] = out.frames
    return Store(directory, pads, plaintexts, frames)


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
def channel(serve: Serve, store: Store, tmp_path: Path, log: Logger) -> Channel:
    """A relay forwarding to a receiver that shares the key store."""
    bob_port = serve(partial(bob.handle_session, keys_dir=store.directory, log=log))
    capture_dir = tmp_path / "capture"
    wire_port = serve(
        partial(
            wire.handle_session,
            upstream_host="127.0.0.1",
            upstream_port=bob_port,
            capture_dir=capture_dir,
            log=log,
        )
    )
    return Channel(wire_port, capture_dir, store)
