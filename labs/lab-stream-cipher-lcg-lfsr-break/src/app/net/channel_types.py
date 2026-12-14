"""The values the network tests pass around: a channel and its traffic.

Used by the tests of steps 1 to 3 and 6 of the lecture. Lives apart from
the fixtures so tests import these types from a plain module rather than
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
class Channel:
    """A running relay in front of a running receiver, and what to send."""

    wire_port: int
    capture_dir: Path
    # Where the keys and the sent records of the sessions are stored.
    keys_dir: Path
    # Per session, frames encrypted under the session's real key, at
    # consecutive offsets; their plaintexts are in the sent record.
    frames: dict[str, tuple[Captured, ...]]
