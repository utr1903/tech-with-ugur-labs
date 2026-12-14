"""Steps 1 to 3 and 6 of the lecture, `make lcg`, `make lcg-secret`,
`make lfsr` and `make control`: alice encrypts messages and sends them.

The ciphertext travels through the wire, which records it for Eve, to
bob, who decrypts it and reports how many messages came out right. Each
message takes the next unused keystream bytes, so a rerun continues
where the last session stopped and no keystream byte is ever used twice.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.commands.send_report import report_session
from app.errors import VerificationError
from app.keys.messages import SESSIONS, read_source, select_messages
from app.keys.store import (
    Sent,
    load_key,
    load_scenario,
    load_used,
    save_sent,
    save_used,
    wire_key_name,
)
from app.logging_setup import Logger
from app.net.alice import send_session
from app.net.encrypt import encrypt_session
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app send <session>` to the parser."""
    parser = subparsers.add_parser("send", help="encrypt messages and send them")
    parser.add_argument("session", choices=SESSIONS)
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Sends one session under `args.session` and checks bob's receipt."""
    session: str = args.session
    name = wire_key_name(session)
    # Keys first: with none stored the error names the step to run.
    scenario = load_scenario(settings.keys_dir, log=log)
    key = load_key(name, settings.keys_dir, log=log)
    # Where the last session stopped; 0 for keys that never sent.
    start = load_used(name, settings.keys_dir, log=log)
    # The seed picks the messages, so a run can be repeated exactly.
    source = read_source(settings.messages_file)
    messages = select_messages(source, seed=scenario.seed, session=session)
    out = encrypt_session(key, start, messages)
    # Persisted BEFORE any byte goes out: a crash after this line can
    # waste keystream bytes, but a rerun can never use them a second time.
    save_used(name, out.used, settings.keys_dir, log=log)
    # Bob reads this record to judge what he decrypts, so it must exist
    # before the first message leaves; it replaces the previous run's.
    # If the send itself then fails (bob down), the used offset and the
    # record have moved on while the capture is still the previous run's;
    # the next successful send replaces both, and nothing is reused.
    offsets = tuple(f.offset for f in out.frames)
    save_sent(Sent(session, messages, offsets), settings.keys_dir, log=log)
    receipt = send_session(
        session, out.frames, host=settings.wire_host, port=settings.wire_port, log=log
    )
    report_session(session, start, out.frames, out.used, receipt)
    # A session only counts when every message arrived and decrypted right.
    if receipt.matched < receipt.received or receipt.received < len(out.frames):
        raise VerificationError(
            f"bob matched {receipt.matched} of {len(out.frames)} messages sent"
        )
