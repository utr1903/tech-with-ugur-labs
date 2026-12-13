"""Bob's side of steps 1 and 3: the receiver listens for sessions.

Runs for as long as the lab is up, decrypting what arrives with the
session's pad and sending back a receipt.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.logging_setup import Logger
from app.net.bob import serve_receiver
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app listen` to the parser."""
    subparsers.add_parser("listen", help="run bob, the receiver").set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Serves the receiver on the configured port until stopped."""
    log.info("Listening...", command=args.command)
    serve_receiver(port=settings.bob_port, keys_dir=settings.keys_dir, log=log)
