"""The network of steps 1, 2, 3 and 5: reaching a peer still starting up.

When the lab starts, alice may dial the wire before it listens, and the
wire may dial bob before he listens. A refusal in the first moments is
not a failure, so connecting retries for a short while.
"""

from __future__ import annotations

import socket
import time

# Seconds to keep retrying a refused connection. Containers start within
# a second or two of each other; 5 covers that and still fails fast when
# a peer is really down.
CONNECT_DEADLINE = 5.0

# Seconds between two attempts: short enough to connect soon after the
# peer starts, long enough not to spin the CPU.
_RETRY_PAUSE = 0.05


def connect_with_retry(
    host: str, port: int, *, timeout: float, deadline: float | None = None
) -> socket.socket:
    """Connects to `host:port`, retrying refusals until the deadline."""
    limit = CONNECT_DEADLINE if deadline is None else deadline
    give_up = time.monotonic() + limit
    while True:
        try:
            return socket.create_connection((host, port), timeout=timeout)
        except ConnectionRefusedError:
            # Refused means nobody listens yet; any other error is real.
            if time.monotonic() >= give_up:
                raise
            time.sleep(_RETRY_PAUSE)
