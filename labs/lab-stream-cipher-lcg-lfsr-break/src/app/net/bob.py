"""Steps 1 to 3 and 6 of the lecture: bob, the receiver at the end of the wire.

Bob reads every session the wire forwards and answers with a receipt.
He holds no key here, so he counts the messages that arrive and, unable
to decrypt any of them, reports none as matching what alice sent.
"""

from __future__ import annotations

import socket
from functools import partial
from typing import BinaryIO

from app.logging_setup import Logger
from app.net.frames import open_streams, read_frame, read_required, write_frame
from app.net.listener import accept_loop, open_listener
from app.net.protocol import encode_receipt, parse_hello, parse_message


def _count_messages(stream: BinaryIO) -> int:
    """Reads the session's message frames; returns how many arrived."""
    received = 0
    # Every frame is parsed, so a malformed one fails the session even
    # though its bytes are not used.
    while (frame := read_frame(stream)) is not None:
        parse_message(frame)
        received += 1
    return received


def handle_session(connection: socket.socket, *, log: Logger) -> None:
    """Receives one session on `connection` and answers with a receipt."""
    try:
        log.info("Receiving session...")
        # The hello names the session; an unknown name ends it here.
        stream, replies = open_streams(connection)
        session = parse_hello(read_required(stream, "hello"))
        received = _count_messages(stream)
        # Without a key nothing can be decrypted, so nothing matches.
        write_frame(replies, encode_receipt(received, 0))
    except Exception:
        log.exception("Receiving session failed.")
        raise
    else:
        log.info("Receiving session succeeded.", session=session, received=received)


def serve_receiver(*, port: int, log: Logger) -> None:
    """Receives sessions forever, one at a time."""
    handle = partial(handle_session, log=log)
    # The with block closes the listening socket however the loop ends.
    with open_listener(port) as listener:
        accept_loop(listener, handle, log=log)
