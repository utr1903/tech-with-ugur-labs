"""The values the network tests pass around: a key store and a channel.

Lives apart from the fixtures so tests import these types from a plain
module rather than from a `conftest`.
"""

from __future__ import annotations

import socket
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from app.keys.generate import KeySet

# Starts a session handler on an ephemeral port and returns that port.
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
