"""Checks for connecting to a peer that is still starting."""

from __future__ import annotations

import socket
import threading

import pytest

from app.errors import FrameError
from app.logging_setup import Logger
from app.net.alice import send_session
from app.net.capture import Captured
from app.net.connect import connect_with_retry
from app.net.listener import open_listener

_HOST = "127.0.0.1"


def _free_port() -> int:
    """Returns a port that nothing listens on right now."""
    probe = open_listener(0)
    port = int(probe.getsockname()[1])
    probe.close()
    return port


def test_connect_waits_for_a_listener_that_starts_late() -> None:
    # Property: a refusal before the peer listens is retried, not raised.
    port = _free_port()
    started = threading.Event()
    holder: list[socket.socket] = []

    def start_late() -> None:
        """Opens the listener only once the first attempt was refused."""
        started.wait()
        holder.append(open_listener(port))

    thread = threading.Thread(target=start_late)
    thread.start()
    # The first attempt is refused; only then is the listener released.
    threading.Timer(0.2, started.set).start()
    with connect_with_retry(_HOST, port, timeout=2, deadline=3):
        pass
    thread.join()
    holder[0].close()


def test_connect_to_a_port_that_never_opens_fails_after_the_deadline() -> None:
    # Property: a peer that never listens still ends in the refusal.
    with pytest.raises(ConnectionRefusedError):
        connect_with_retry(_HOST, _free_port(), timeout=1, deadline=0.3)


def test_send_to_a_dead_port_is_a_frame_error(log: Logger) -> None:
    # Property: the sender reports a dead relay as FrameError once the deadline passes.
    frames = (Captured(0, b"a"),)
    with pytest.raises(FrameError, match="channel closed"):
        send_session("lcg", frames, host=_HOST, port=_free_port(), log=log)
