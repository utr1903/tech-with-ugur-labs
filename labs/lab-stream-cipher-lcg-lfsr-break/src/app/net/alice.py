"""Steps 1 to 3 and 6 of the lecture: alice puts ciphertext on the wire.

This module does no encryption: it only frames each keystream offset
and ciphertext it is given, sends them and reads the receiver's receipt.
"""

from __future__ import annotations

import socket
from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import FrameError
from app.logging_setup import Logger
from app.net.capture import Captured
from app.net.connect import connect_with_retry
from app.net.frames import open_streams, read_required, write_frame
from app.net.protocol import (
    SESSION_TIMEOUT,
    encode_hello,
    encode_message,
    parse_receipt,
)
from app.net.sessions import SESSIONS


@dataclass(frozen=True)
class Receipt:
    """What the receiver reports: messages seen and messages that matched."""

    received: int
    matched: int


def _exchange(
    session: str, payloads: Sequence[bytes], *, host: str, port: int
) -> tuple[int, int]:
    """Runs the session on the wire; returns the receipt's two counts."""
    try:
        with connect_with_retry(host, port, timeout=SESSION_TIMEOUT) as sock:
            incoming, outgoing = open_streams(sock)
            # Hello first, so the wire and bob know which session follows.
            write_frame(outgoing, encode_hello(session))
            for payload in payloads:
                write_frame(outgoing, payload)
            # Half-close says "that was everything" yet keeps the
            # connection open for the receipt.
            sock.shutdown(socket.SHUT_WR)
            return parse_receipt(read_required(incoming, "receipt"))
    except OSError as err:
        # A refused, reset, broken or timed-out connection all mean the
        # receipt never came; the reader needs one actionable message.
        raise FrameError(
            "the channel closed before a receipt arrived: is the relay "
            "running, and did the receiver accept the session?"
        ) from err


def send_session(
    session: str,
    frames: Sequence[Captured],
    *,
    host: str,
    port: int,
    log: Logger,
) -> Receipt:
    """Sends one session of already-encrypted messages; returns the receipt."""
    # Refuse bad input before dialling, so nothing half-valid is sent.
    if session not in SESSIONS:
        raise FrameError(f"unknown session {session!r}")
    payloads = [encode_message(f.offset, f.ciphertext) for f in frames]
    try:
        log.info("Sending session...", session=session, messages=len(payloads))
        received, matched = _exchange(session, payloads, host=host, port=port)
    except Exception:
        log.exception("Sending session failed.", session=session, port=port)
        raise
    else:
        log.info("Sending session succeeded.", received=received, matched=matched)
        return Receipt(received, matched)
