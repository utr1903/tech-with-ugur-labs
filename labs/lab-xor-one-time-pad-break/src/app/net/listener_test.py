"""Checks for the accept loop that keeps a server running."""

from __future__ import annotations

import errno
import socket
import threading

import structlog

from app.logging_setup import Logger, get_logger
from app.net.listener import accept_loop, open_listener, stop_listener

_HOST = "127.0.0.1"


class _FlakyListener(socket.socket):
    """A listener whose first accept fails the way a transient error does."""

    failures = 1

    def accept(self) -> tuple[socket.socket, tuple[str, int]]:
        """Fails once with ECONNABORTED, then behaves normally."""
        if self.failures > 0:
            self.failures -= 1
            raise OSError(errno.ECONNABORTED, "connection aborted")
        connection, peer = super().accept()
        return connection, (str(peer[0]), int(peer[1]))


class _WatchedListener(socket.socket):
    """A listener that signals when the loop is about to block in accept."""

    def __init__(self) -> None:
        """Creates the socket and the event the test waits on."""
        super().__init__(socket.AF_INET, socket.SOCK_STREAM)
        self.entered = threading.Event()

    def accept(self) -> tuple[socket.socket, tuple[str, int]]:
        """Announces the call, then blocks in the real accept."""
        self.entered.set()
        connection, peer = super().accept()
        return connection, (str(peer[0]), int(peer[1]))


def _flaky_listener() -> _FlakyListener:
    """Builds a listening _FlakyListener on an ephemeral port."""
    listener = _FlakyListener(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind((_HOST, 0))
    listener.listen()
    return listener


def test_closed_listener_ends_the_loop(log: Logger) -> None:
    # Property: closing the listener makes accept_loop return.
    listener = open_listener(0)
    listener.close()
    accept_loop(listener, lambda _connection: None, log=log)


def test_transient_accept_error_is_logged_and_serving_continues() -> None:
    # Property: a failed accept is logged, then the next session is served.
    served = threading.Event()
    listener = _flaky_listener()
    port = int(listener.getsockname()[1])
    with structlog.testing.capture_logs() as entries:
        log = get_logger()
        thread = threading.Thread(
            target=accept_loop,
            args=(listener, lambda _connection: served.set()),
            kwargs={"log": log},
        )
        thread.daemon = True
        thread.start()
        socket.create_connection((_HOST, port), timeout=5).close()
        assert served.wait(timeout=5)
        stop_listener(listener)
        thread.join(timeout=5)
    events = [entry["event"] for entry in entries]
    assert "Accepting session failed." in events
    assert not thread.is_alive()


def test_failing_handler_does_not_stop_the_loop() -> None:
    # Property: a handler that raises costs one session, not the server.
    seen: list[int] = []
    done = threading.Event()

    def handle(connection: socket.socket) -> None:
        """Fails on the first session and succeeds on the second."""
        seen.append(1)
        if len(seen) == 1:
            raise ValueError("boom")
        done.set()
        connection.close()

    listener = open_listener(0)
    port = int(listener.getsockname()[1])
    with structlog.testing.capture_logs() as entries:
        log = get_logger()
        thread = threading.Thread(
            target=accept_loop, args=(listener, handle), kwargs={"log": log}
        )
        thread.daemon = True
        thread.start()
        for _ in range(2):
            socket.create_connection((_HOST, port), timeout=5).close()
        assert done.wait(timeout=5)
        stop_listener(listener)
        thread.join(timeout=5)
    assert "Session dropped, serving the next one." in [e["event"] for e in entries]
    assert not thread.is_alive()


def test_stop_wakes_a_loop_blocked_in_accept(log: Logger) -> None:
    # Property: stopping ends the loop even while it waits inside accept.
    listener = _WatchedListener()
    listener.bind((_HOST, 0))
    listener.listen()
    thread = threading.Thread(
        target=accept_loop,
        args=(listener, lambda _connection: None),
        kwargs={"log": log},
    )
    thread.daemon = True
    thread.start()
    assert listener.entered.wait(timeout=5)
    with structlog.testing.capture_logs() as entries:
        stop_listener(listener)
        thread.join(timeout=5)
    assert not thread.is_alive()
    # A stop is not a fault, so nothing is logged as a failed accept.
    assert "Accepting session failed." not in [e["event"] for e in entries]
