"""Steps 1 and 3 of the lecture, `make otp` and `make restart`: alice
encrypts messages under a pad and sends them.

The ciphertext travels through the wire, which records it for Eve, to
bob, who decrypts it and reports how many messages came out right.
Under `otp` no pad byte is ever used twice, so alice refuses a message
the rest of the pad cannot cover, and once a session has gone out under
a pad she refuses to send under it again.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled, preview
from app.errors import VerificationError
from app.keys.messages import SESSIONS, read_source, select_messages
from app.keys.store import (
    Sent,
    load_pad,
    load_scenario,
    load_used,
    save_sent,
    save_used,
)
from app.logging_setup import Logger
from app.net.alice import Receipt, send_session
from app.net.encrypt import Encrypted, encrypt_restart, encrypt_strict
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app send <session>` to the parser."""
    parser = subparsers.add_parser("send", help="encrypt messages and send them")
    parser.add_argument("session", choices=SESSIONS)
    parser.set_defaults(run=run)


def _messages(count: int) -> str:
    """Says "1 message" or "N messages"."""
    return f"{count} message" if count == 1 else f"{count} messages"


def _pad_line(pad: bytes, used: int) -> None:
    """Writes how much of the strict pad is spent."""
    # Sizes only: the pad's bytes are the secret. A stored offset past
    # the pad's end must not print a negative count, so say 0 left.
    labelled("pad", f"{used} of {len(pad)} bytes used, {max(0, len(pad) - used)} left")


def _report_spent(pad: bytes, used: int) -> None:
    """Explains a rerun that sent nothing because this pad already carried a session."""
    write_line("One-time pad: nothing sent, a session already went out under this pad")
    _pad_line(pad, used)
    labelled("next", "run `make keys` to draw a new pad; a pad byte is never reused")


def _report(session: str, pad: bytes, out: Encrypted, receipt: Receipt) -> None:
    """Writes what went over the wire and what bob confirmed."""
    sent = _messages(len(out.frames))
    if session == "otp":
        write_line(f"One-time pad: {sent} sent, each under pad bytes never used before")
    else:
        write_line(f"Restart: {sent} sent, every one from pad offset 0")
    # Deliberate: this is alice's own view, where she holds both sides. XOR
    # the two previews and the result is the first pad bytes; that is why
    # the pad stays with her and only ciphertext crosses the wire.
    labelled("plaintext", preview(out.messages[0].decode("ascii", "replace")))
    # Ciphertext is public: it is exactly what the wire records.
    labelled("ciphertext", preview(out.frames[0].ciphertext.hex()))
    if session == "otp":
        _pad_line(pad, out.used)
        if out.refusal is not None:
            labelled(
                "refused",
                f"message {len(out.frames) + 1} needs {out.refusal.needed} bytes "
                f"of pad, only {out.refusal.left} are left",
            )
    labelled("bob", f"received {receipt.received}, matched {receipt.matched}")


def _encrypt(session: str, pad: bytes, messages: tuple[bytes, ...]) -> Encrypted:
    """Encrypts the session; under `otp` from pad offset 0 of a fresh pad."""
    # Only a fresh pad reaches here under `otp`, so its first byte is the
    # first unused one; `restart` starts over on purpose, which is the
    # mistake step 3 breaks.
    if session == "otp":
        return encrypt_strict(pad, 0, messages)
    return encrypt_restart(pad, messages)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Sends one session under `args.session` and checks bob's receipt."""
    session: str = args.session
    # Keys first: with none stored the error names the step to run.
    scenario = load_scenario(settings.keys_dir, log=log)
    pad = load_pad(f"{session}-wire", settings.keys_dir, log=log)
    # One session per pad: a rerun would replace the capture and the sent
    # record that the break and the verifier judge, so it opens no session
    # at all and both stay as they were. Only `make keys` starts over.
    if session == "otp":
        used = load_used(settings.keys_dir, log=log)
        if used > 0:
            _report_spent(pad, used)
            return
    # The seed picks the messages, so a run can be repeated exactly.
    source = read_source(settings.messages_file)
    messages = select_messages(source, seed=scenario.seed, session=session)
    out = _encrypt(session, pad, messages)
    if session == "otp":
        # Persisted BEFORE any byte goes out: a crash after this line can
        # waste pad bytes, but a rerun can never use them a second time.
        save_used(out.used, settings.keys_dir, log=log)
    # Bob reads this record to judge what he decrypts, so it must exist
    # before the first message leaves.
    offsets = tuple(f.offset for f in out.frames)
    save_sent(
        Sent(session, out.messages, offsets, out.refusal), settings.keys_dir, log=log
    )
    receipt = send_session(
        session, out.frames, host=settings.wire_host, port=settings.wire_port, log=log
    )
    _report(session, pad, out, receipt)
    # A session only counts when every message arrived and decrypted right.
    if receipt.matched < receipt.received or receipt.received < len(out.frames):
        raise VerificationError(
            f"bob matched {receipt.matched} of {len(out.frames)} messages sent"
        )
