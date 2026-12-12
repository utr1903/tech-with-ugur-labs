"""Steps 1, 2, 3 and 5 of the lecture: alice puts ciphertext on the wire.

The command that owns the keys encrypts; this module only frames the
ciphertext, sends it and reads the receiver's receipt.
"""

from __future__ import annotations

import socket
from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import FrameError
from app.logging_setup import Logger
from app.net.connect import connect_with_retry
from app.net.frames import open_streams, read_required, write_frame
from app.net.protocol import (
    CIPHERS,
    SESSION_TIMEOUT,
    check_ciphertext,
    encode_hello,
    parse_receipt,
)


@dataclass(frozen=True)
class Receipt:
    """What the receiver reports: messages seen and messages that matched."""

    received: int
    matched: int


def _exchange(
    cipher: str, frames: Sequence[str], *, host: str, port: int
) -> tuple[int, int]:
    """Runs the session on the wire; returns the receipt's two counts."""
    try:
        with connect_with_retry(host, port, timeout=SESSION_TIMEOUT) as sock:
            incoming, outgoing = open_streams(sock)
            # Hello first, so the wire and bob know which cipher follows.
            write_frame(outgoing, encode_hello(cipher))
            for frame in frames:
                write_frame(outgoing, frame.encode("ascii"))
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
    cipher: str,
    ciphertexts: Sequence[str],
    *,
    host: str,
    port: int,
    log: Logger,
) -> Receipt:
    """Sends one session of already-encrypted messages; returns the receipt."""
    # Refuse bad input before dialling, so nothing half-valid is sent.
    if cipher not in CIPHERS:
        raise FrameError(f"unknown cipher {cipher!r}")
    frames = [check_ciphertext(text.encode("ascii", "replace")) for text in ciphertexts]
    try:
        log.info("Sending session...", cipher=cipher, messages=len(frames), port=port)
        received, matched = _exchange(cipher, frames, host=host, port=port)
    except Exception:
        log.exception("Sending session failed.", cipher=cipher, port=port)
        raise
    else:
        log.info("Sending session succeeded.", received=received, matched=matched)
        return Receipt(received, matched)
