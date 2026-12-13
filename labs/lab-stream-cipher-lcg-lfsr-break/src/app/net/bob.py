"""Steps 1 to 3 and 6 of the lecture: bob decrypts with the shared key.

Only the sender and the receiver hold the key store; the receiver
proves the channel worked by matching what it decrypts against what
the sender recorded sending.
"""

from __future__ import annotations

import socket
from functools import partial
from pathlib import Path
from typing import BinaryIO

from app.keys.store import Sent, load_key, load_sent, wire_key_name
from app.keystream.generator import GeneratorKey
from app.logging_setup import Logger
from app.net.capture import Captured
from app.net.encrypt import decrypt_frame
from app.net.frames import open_streams, read_frame, read_required, write_frame
from app.net.listener import accept_loop, open_listener
from app.net.protocol import encode_receipt, parse_hello, parse_message


def _count_matches(stream: BinaryIO, key: GeneratorKey, sent: Sent) -> tuple[int, int]:
    """Reads the session's messages; returns (received, matched)."""
    received = matched = 0
    # Message i of the session is checked against message i that was
    # sent; a message past the end of the record can never match.
    while (frame := read_frame(stream)) is not None:
        offset, ciphertext = parse_message(frame)
        # Compare position and length with what alice recorded BEFORE
        # decrypting: a frame that differs in either cannot match, and the
        # offset travels in clear, so a forged one near 2^32 would make
        # the generator step about a billion times while the receiver
        # serves nobody else. Such a frame counts as received, unmatched.
        if (
            received < len(sent.messages)
            and offset == sent.offsets[received]
            and len(ciphertext) == len(sent.messages[received])
        ):
            # m = c XOR z, with the offset the frame carries.
            plaintext = decrypt_frame(key, Captured(offset, ciphertext))
            matched += plaintext == sent.messages[received]
        received += 1
    return received, matched


def handle_session(connection: socket.socket, *, keys_dir: Path, log: Logger) -> None:
    """Receives one session on `connection` and answers with a receipt."""
    try:
        log.info("Receiving session...", keys_dir=str(keys_dir))
        # The hello names the session; it is public, only the key is secret.
        stream, replies = open_streams(connection)
        session = parse_hello(read_required(stream, "hello"))
        # Key and record are read per session, so new keys or a new run
        # of the sender are picked up without restarting the receiver.
        key = load_key(wire_key_name(session), keys_dir, log=log)
        sent = load_sent(session, keys_dir, log=log)
        received, matched = _count_matches(stream, key, sent)
        write_frame(replies, encode_receipt(received, matched))
    except Exception:
        log.exception("Receiving session failed.", keys_dir=str(keys_dir))
        raise
    else:
        log.info(
            "Receiving session succeeded.",
            session=session,
            received=received,
            matched=matched,
        )


def serve_receiver(*, port: int, keys_dir: Path, log: Logger) -> None:
    """Receives sessions forever, one at a time."""
    handle = partial(handle_session, keys_dir=keys_dir, log=log)
    # The with block closes the listening socket however the loop ends.
    with open_listener(port) as listener:
        accept_loop(listener, handle, log=log)
