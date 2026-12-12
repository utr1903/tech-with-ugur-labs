"""Step one of the lecture: draw every secret key from one seed.

Run as alice. The keys are written to the key store, which only the
sender, the receiver and the vault can read. They are never printed.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled
from app.keys.generate import generate_keys
from app.keys.store import save_keys
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app keys --seed N` to the parser."""
    parser = subparsers.add_parser("keys", help="draw all keys from one seed")
    parser.add_argument("--seed", type=int, required=True)
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws the keys for `args.seed` and stores them."""
    # One seed gives every key, so a run can be repeated exactly.
    keys = generate_keys(args.seed)
    save_keys(keys, settings.keys_dir, log=log)
    write_line(f"Keys drawn from seed {args.seed}")
    labelled("stored", "in the key store, readable by alice, bob and the vault only")
    # `make keys` wiped every volume before this ran; say so.
    write_line("Previous captures, images and findings were cleared.")
