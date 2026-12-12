"""Fixtures that stand up the sender, relay and receiver over loopback.

Each server runs in a daemon thread on an ephemeral port, so tests need
no fixed ports and no sleeps: the port is listening before the thread
starts, and connections simply queue until the server accepts them.
"""

from __future__ import annotations

import socket
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters
from app.keys.generate import KeySet, generate_control_key, generate_keys
from app.keys.store import save_keys, save_sent
from app.logging_setup import Logger
from app.net import bob, connect, wire
from app.net.listener import accept_loop, open_listener
from app.tuning import MESSAGE_LETTERS

_SEED = 11


@pytest.fixture(autouse=True)
def _short_connect_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keeps tests of dead peers fast: the real deadline is seconds long."""
    monkeypatch.setattr(connect, "CONNECT_DEADLINE", 0.3)


type Serve = Callable[[Callable[[socket.socket], None]], int]


@dataclass(frozen=True)
class Store:
    """A populated key store and the ciphertext of each cipher."""

    directory: Path
    keys: KeySet
    plaintexts: tuple[str, ...]
    ciphertexts: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class Channel:
    """A running relay in front of a running receiver."""

    wire_port: int
    capture_dir: Path
    store: Store


def _encrypt(
    cipher: str, keys: KeySet, control_key: tuple[int, ...], m: tuple[int, ...]
) -> str:
    """Encrypts one message under the named cipher."""
    # Each message restarts its key at position 0, as the lab's sender does.
    if cipher == "caesar":
        return to_letters(shift.encrypt(m, keys.shift, LETTERS))
    if cipher == "substitution":
        return to_letters(substitution.encrypt(m, keys.substitution))
    key = keys.vigenere if cipher == "vigenere" else control_key
    return to_letters(vigenere.encrypt(m, key, LETTERS))


@pytest.fixture
def store(tmp_path: Path, log: Logger, messages: tuple[tuple[int, ...], ...]) -> Store:
    """A key store holding keys and sent records for all four ciphers."""
    keys = generate_keys(_SEED)
    control_key = generate_control_key(_SEED, MESSAGE_LETTERS)
    directory = tmp_path / "keys"
    save_keys(keys, directory, log=log)
    plaintexts = tuple(to_letters(m) for m in messages)
    ciphertexts: dict[str, tuple[str, ...]] = {}
    keys_by_cipher = {
        "caesar": (keys.shift,),
        "substitution": keys.substitution,
        "vigenere": keys.vigenere,
        "control": control_key,
    }
    for cipher, key in keys_by_cipher.items():
        save_sent(cipher, plaintexts, key, directory, log=log)
        ciphertexts[cipher] = tuple(
            _encrypt(cipher, keys, control_key, m) for m in messages
        )
    return Store(directory, keys, plaintexts, ciphertexts)


@pytest.fixture
def serve(log: Logger) -> Iterator[Serve]:
    """Starts a session handler on an ephemeral port and returns the port."""
    listeners: list[socket.socket] = []

    def start(handle: Callable[[socket.socket], None]) -> int:
        listener = open_listener(0)
        listeners.append(listener)
        thread = threading.Thread(
            target=accept_loop, args=(listener, handle), kwargs={"log": log}
        )
        # Daemon: a server blocked in accept must not keep pytest alive.
        thread.daemon = True
        thread.start()
        return int(listener.getsockname()[1])

    yield start
    for listener in listeners:
        listener.close()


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
