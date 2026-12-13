"""The wire's side of steps 1 and 3: the relay Eve can listen to.

Runs for as long as the lab is up, forwarding every session from alice
to bob and recording the pad offsets and ciphertext it carries. It
holds no pad.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.logging_setup import Logger
from app.net.wire import serve_relay
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app relay` to the parser."""
    subparsers.add_parser("relay", help="run the wire, the tapped relay").set_defaults(
        run=run
    )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Relays sessions between alice and bob until stopped."""
    log.info("Relaying...", command=args.command)
    serve_relay(
        listen_port=settings.wire_port,
        upstream_host=settings.bob_host,
        upstream_port=settings.bob_port,
        capture_dir=settings.capture_dir,
        log=log,
    )
