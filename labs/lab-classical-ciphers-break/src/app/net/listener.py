"""Listening sockets and the accept loop shared by relay and receiver.

Both servers handle one session at a time and must outlive any single
failed session, so the loop lives here once.
"""

from __future__ import annotations

import contextlib
import socket
from collections.abc import Callable

from app.logging_setup import Logger
from app.net.protocol import SESSION_TIMEOUT


def open_listener(port: int) -> socket.socket:
    """Opens a listening TCP socket on every interface; 0 picks a free port."""
    # 0.0.0.0 because the servers run in containers, where the peer
    # arrives on the container's own address.
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Reuse lets a restarted server rebind while old connections linger.
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("0.0.0.0", port))
    listener.listen()
    return listener


def accept_loop(
    listener: socket.socket,
    handle: Callable[[socket.socket], None],
    *,
    log: Logger,
) -> None:
    """Serves sessions one at a time until the listener is closed."""
    log.info("Serving sessions...", port=listener.getsockname()[1])
    while True:
        try:
            connection, peer = listener.accept()
        except OSError:
            # Closing the listener is how a server is asked to stop.
            return
        # A silent peer must not hold the only session slot forever.
        connection.settimeout(SESSION_TIMEOUT)
        with connection, contextlib.suppress(Exception):
            # `handle` logs its own failure, so the loop only has to
            # survive it and take the next connection.
            log.info("Session accepted.", peer=f"{peer[0]}:{peer[1]}")
            handle(connection)
