"""Steps 1, 2, 3 and 5 of the lecture: bob decrypts with the shared keys.

Only the sender and the receiver hold the key store; the receiver
proves the channel worked by matching what it decrypts against what
the sender recorded sending.
"""

from __future__ import annotations

import hashlib
import socket
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import BinaryIO

from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, normalise, to_letters, to_symbols
from app.keys.generate import KeySet
from app.keys.store import Sent, load_keys, load_sent
from app.logging_setup import Logger
from app.net.frames import open_streams, read_frame, read_required, write_frame
from app.net.listener import accept_loop, open_listener
from app.net.protocol import check_ciphertext, encode_receipt, parse_hello

type Decrypt = Callable[[tuple[int, ...]], tuple[int, ...]]


def _decrypter(cipher: str, keys: KeySet, sent: Sent) -> Decrypt:
    """Returns the decryption of `cipher`, keyed from the shared store."""
    # The key store is the source of truth for the three keyed ciphers.
    if cipher == "caesar":
        return partial(shift.decrypt, k=keys.shift, n=LETTERS)
    if cipher == "substitution":
        return partial(substitution.decrypt, pi=keys.substitution)
    if cipher == "vigenere":
        return partial(vigenere.decrypt, k=keys.vigenere, n=LETTERS)
    # The control case is a one-time pad, kept with its sent record.
    return partial(vigenere.decrypt, k=sent.key, n=LETTERS)


def _digest(letters: str) -> str:
    """Returns the SHA-256 of the normalised letters of a message."""
    return hashlib.sha256(normalise(letters).encode("ascii")).hexdigest()


def _count_matches(stream: BinaryIO, decrypt: Decrypt, sent: Sent) -> tuple[int, int]:
    """Reads the session's messages; returns (received, matched)."""
    received = matched = 0
    # Message i of the session is checked against message i that was
    # sent; a message past the end of the record can never match.
    while (frame := read_frame(stream)) is not None:
        ciphertext = check_ciphertext(frame)
        plaintext = to_letters(decrypt(to_symbols(ciphertext)))
        if received < len(sent.messages):
            # SHA-256(plaintext) == SHA-256(sent message), over letters
            matched += _digest(plaintext) == _digest(sent.messages[received])
        received += 1
    return received, matched


def handle_session(connection: socket.socket, *, keys_dir: Path, log: Logger) -> None:
    """Receives one session on `connection` and answers with a receipt."""
    try:
        log.info("Receiving session...", keys_dir=str(keys_dir))
        # The hello names the cipher; it is public, only the key is secret.
        stream, replies = open_streams(connection)
        cipher = parse_hello(read_required(stream, "hello"))
        # Keys and record are read per session, so a new run of the
        # sender is picked up without restarting the receiver.
        keys = load_keys(keys_dir, log=log)
        sent = load_sent(cipher, keys_dir, log=log)
        received, matched = _count_matches(stream, _decrypter(cipher, keys, sent), sent)
        write_frame(replies, encode_receipt(received, matched))
    except Exception:
        log.exception("Receiving session failed.", keys_dir=str(keys_dir))
        raise
    else:
        log.info(
            "Receiving session succeeded.",
            cipher=cipher,
            received=received,
            matched=matched,
        )


def serve_receiver(*, port: int, keys_dir: Path, log: Logger) -> None:
    """Receives sessions forever, one at a time."""
    handle = partial(handle_session, keys_dir=keys_dir, log=log)
    # The with block closes the listening socket however the loop ends.
    with open_listener(port) as listener:
        accept_loop(listener, handle, log=log)
