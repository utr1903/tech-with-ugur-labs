"""Step two of the lecture: alice encrypts messages and sends them.

The ciphertext travels through the wire, which records it for Eve, to
bob, who decrypts it and reports how many messages came out right.
"""

from __future__ import annotations

import argparse

from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters, to_symbols
from app.commands.render import Subparsers, labelled, preview
from app.errors import KeyStoreError, VerificationError
from app.keys.generate import KeySet, generate_control_key
from app.keys.messages import select_messages
from app.keys.store import load_keys, save_sent
from app.logging_setup import Logger
from app.net.alice import send_session
from app.net.protocol import CIPHERS
from app.output import write_line
from app.settings import Settings
from app.tuning import CONTROL_LETTERS, MESSAGE_COUNT, MESSAGE_LETTERS


def register(subparsers: Subparsers) -> None:
    """Adds `app send <cipher>` to the parser."""
    parser = subparsers.add_parser("send", help="encrypt messages and send them")
    parser.add_argument("cipher", choices=CIPHERS)
    parser.set_defaults(run=run)


def _key_for(cipher: str, keys: KeySet) -> tuple[int, ...]:
    """Returns the key alice encrypts `cipher` messages with."""
    # The control case draws a fresh one-time key as long as its message.
    if cipher == "control":
        return generate_control_key(keys.seed, CONTROL_LETTERS)
    return {
        "caesar": (keys.shift,),
        "substitution": keys.substitution,
        "vigenere": keys.vigenere,
    }[cipher]


def _encrypt(cipher: str, key: tuple[int, ...], plaintext: str) -> str:
    """Encrypts one message; every message restarts its key at position 0."""
    m = to_symbols(plaintext)
    if cipher == "caesar":
        return to_letters(shift.encrypt(m, key[0], LETTERS))
    if cipher == "substitution":
        return to_letters(substitution.encrypt(m, key))
    # Vigenere and the one-time pad are the same cipher; only the key
    # differs, and the pad's key is as long as the message.
    return to_letters(vigenere.encrypt(m, key, LETTERS))


def _read_source(settings: Settings) -> str:
    """Reads the book the messages are cut from."""
    try:
        return settings.messages_file.read_text(encoding="utf-8")
    # A missing file and a file that is not UTF-8 text are equally unusable.
    except (OSError, UnicodeDecodeError) as err:
        raise KeyStoreError(
            f"cannot read the messages at {settings.messages_file}"
        ) from err


def _headline(cipher: str, count: int) -> str:
    """Names the session in one line."""
    if cipher == "control":
        return f"Control: {count} message of {CONTROL_LETTERS} letters, one-time key"
    return f"{cipher.capitalize()}: {count} messages sent through the wire"


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Sends one session under `args.cipher` and checks bob's receipt."""
    cipher: str = args.cipher
    # Keys first: with none stored the error names the step to run.
    keys = load_keys(settings.keys_dir, log=log)
    # The seed picks the messages, so a run can be repeated exactly.
    one_time = cipher == "control"
    plaintexts = select_messages(
        _read_source(settings),
        seed=keys.seed,
        cipher=cipher,
        count=1 if one_time else MESSAGE_COUNT,
        letters=CONTROL_LETTERS if one_time else MESSAGE_LETTERS,
    )
    key = _key_for(cipher, keys)
    ciphertexts = tuple(_encrypt(cipher, key, m) for m in plaintexts)
    # Bob reads this record to judge what he decrypts, so it must exist
    # before the first message leaves.
    save_sent(cipher, plaintexts, key, settings.keys_dir, log=log)
    receipt = send_session(
        cipher,
        ciphertexts,
        host=settings.wire_host,
        port=settings.wire_port,
        log=log,
    )
    write_line(_headline(cipher, len(ciphertexts)))
    labelled("plaintext", preview(plaintexts[0]))
    labelled("ciphertext", preview(ciphertexts[0]))
    labelled("bob", f"received {receipt.received}, matched {receipt.matched}")
    # A session only counts when every message arrived and decrypted right.
    if receipt.matched < receipt.received or receipt.received < len(ciphertexts):
        raise VerificationError(
            f"bob matched {receipt.matched} of {len(ciphertexts)} messages sent"
        )
