"""Steps 1 to 3 and 6 of the lecture: the wire, the relay Eve taps.

It forwards every frame between sender and receiver and records the
message frames. It never holds a key and never sees plaintext.
"""

from __future__ import annotations

import socket
from functools import partial
from pathlib import Path
from typing import BinaryIO

from app.logging_setup import Logger
from app.net.capture import Captured, append_capture, start_capture
from app.net.connect import connect_with_retry
from app.net.frames import open_streams, read_frame, read_required, write_frame
from app.net.listener import accept_loop, open_listener
from app.net.protocol import SESSION_TIMEOUT, parse_hello, parse_message


def _forward_messages(
    sender: BinaryIO, upstream: BinaryIO, capture_dir: Path, session: str
) -> int:
    """Copies message frames onward, recording each; returns the count."""
    count = 0
    # Frames are relayed in the order they arrive, until the sender
    # half-closes; each is checked and recorded before it moves on.
    while (frame := read_frame(sender)) is not None:
        offset, ciphertext = parse_message(frame)
        append_capture(capture_dir, session, Captured(offset, ciphertext))
        write_frame(upstream, frame)
        count += 1
    return count


def handle_session(
    connection: socket.socket,
    *,
    upstream_host: str,
    upstream_port: int,
    capture_dir: Path,
    log: Logger,
) -> None:
    """Relays one session from `connection` to the receiver and back."""
    try:
        log.info("Relaying session...", upstream_port=upstream_port)
        # The hello is forwarded unchanged; its session name picks the capture.
        sender, replies = open_streams(connection)
        hello = read_required(sender, "hello")
        session = parse_hello(hello)
        # A new session replaces the old capture of that name.
        start_capture(capture_dir, session)
        with connect_with_retry(
            upstream_host, upstream_port, timeout=SESSION_TIMEOUT
        ) as upstream_socket:
            upstream_in, upstream_out = open_streams(upstream_socket)
            write_frame(upstream_out, hello)
            count = _forward_messages(sender, upstream_out, capture_dir, session)
            # Half-close tells the receiver the session is complete,
            # while leaving its reply direction open.
            upstream_socket.shutdown(socket.SHUT_WR)
            receipt = read_required(upstream_in, "receipt")
        # The receipt is not ciphertext, so it goes back unrecorded.
        write_frame(replies, receipt)
    except Exception:
        log.exception("Relaying session failed.", upstream_port=upstream_port)
        raise
    else:
        log.info("Relaying session succeeded.", session=session, messages=count)


def serve_relay(
    *,
    listen_port: int,
    upstream_host: str,
    upstream_port: int,
    capture_dir: Path,
    log: Logger,
) -> None:
    """Forwards and records sessions forever, one at a time."""
    handle = partial(
        handle_session,
        upstream_host=upstream_host,
        upstream_port=upstream_port,
        capture_dir=capture_dir,
        log=log,
    )
    # The with block closes the listening socket however the loop ends.
    with open_listener(listen_port) as listener:
        accept_loop(listener, handle, log=log)
