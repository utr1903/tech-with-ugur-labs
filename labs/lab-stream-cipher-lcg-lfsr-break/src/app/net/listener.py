"""The network of steps 1 to 3 and 6: the accept loop of wire and bob.

Both servers handle one session at a time and must outlive any single
failed session, so the loop lives here once.
"""

from __future__ import annotations

import contextlib
import errno
import socket
import time
from collections.abc import Callable

from app.logging_setup import Logger

# Seconds a peer may stay silent before its session is abandoned. It
# keeps one stalled or malicious connection from hanging a server that
# handles one session at a time.
SESSION_TIMEOUT = 10.0

# fileno() of a closed socket.
_CLOSED = -1

# Seconds to wait after a failed accept before trying again.
_ACCEPT_RETRY_SECONDS = 0.1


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


def stop_listener(listener: socket.socket) -> None:
    """Stops a server, waking its accept loop even if it is blocked in accept."""
    # On Linux, closing a socket does not wake a thread already blocked
    # in accept() on it; shutting it down first does, and that accept
    # then fails with EINVAL, which the loop reads as "stop".
    # Some systems refuse to shut down a listening socket (ENOTCONN);
    # closing it is then all that can be done.
    with contextlib.suppress(OSError):
        listener.shutdown(socket.SHUT_RDWR)
    listener.close()


def accept_loop(
    listener: socket.socket,
    handle: Callable[[socket.socket], None],
    *,
    log: Logger,
) -> None:
    """Serves sessions one at a time until the listener is stopped or closed."""
    # A listener closed before the loop starts has no address to report,
    # and is simply a server that was already asked to stop.
    if listener.fileno() == _CLOSED:
        return
    log.info("Serving sessions...", port=listener.getsockname()[1])
    while True:
        try:
            connection, peer = listener.accept()
        except OSError as err:
            # A closed or shut-down listener is how a server is asked to
            # stop (accept on a socket no longer listening is EINVAL);
            # any other accept failure (a connection reset before accept,
            # no free file descriptors) is transient and must not
            # silently end a server that is meant to run forever.
            if listener.fileno() == _CLOSED or err.errno == errno.EINVAL:
                return
            log.exception("Accepting session failed.")
            # Back off so a persistent fault cannot spin the CPU.
            time.sleep(_ACCEPT_RETRY_SECONDS)
            continue
        # A silent peer must not hold the only session slot forever.
        connection.settimeout(SESSION_TIMEOUT)
        with connection:
            _serve_one(connection, peer, handle, log)


def _serve_one(
    connection: socket.socket,
    peer: tuple[str, int],
    handle: Callable[[socket.socket], None],
    log: Logger,
) -> None:
    """Runs one session, so that its failure cannot stop the loop."""
    try:
        log.info("Session accepted.", peer=f"{peer[0]}:{peer[1]}")
        handle(connection)
    except Exception:
        # The handler's own operation boundary has already logged the
        # traceback once; this line records that the loop carried on.
        log.warning("Session dropped, serving the next one.")
