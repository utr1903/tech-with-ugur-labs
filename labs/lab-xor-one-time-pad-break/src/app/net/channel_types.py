"""The values the network tests pass around: a key store and a channel.

Used by the tests of steps 1 and 3 of the lecture. Lives apart from the
fixtures so tests import these types from a plain module rather than
from a `conftest`.
"""

from __future__ import annotations

import socket
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from app.net.capture import Captured

# Starts a session handler on an ephemeral port and returns that port.
type Serve = Callable[[Callable[[socket.socket], None]], int]


@dataclass(frozen=True)
class Store:
    """A populated key store and, per session, what alice would send."""

    directory: Path
    pads: dict[str, bytes]
    plaintexts: dict[str, tuple[bytes, ...]]
    frames: dict[str, tuple[Captured, ...]]


@dataclass(frozen=True)
class Channel:
    """A running relay in front of a running receiver."""

    wire_port: int
    capture_dir: Path
    store: Store
