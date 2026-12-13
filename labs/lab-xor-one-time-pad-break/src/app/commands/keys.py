"""Before step 1 of the lecture, `make keys`: draw every pad and the scenario.

Run as alice. The pads come from the operating system's random source
and are written to the key store, which only the sender, the receiver,
the vault and the checks can read. Their bytes are never printed, only their sizes.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled
from app.keys.pads import draw_pads
from app.keys.scenario import draw_scenario
from app.keys.store import load_draw, save_draw, save_pad, save_scenario, save_used
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app keys --seed N` to the parser."""
    parser = subparsers.add_parser("keys", help="draw the pads and the scenario")
    parser.add_argument("--seed", type=int, required=True)
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws the scenario for `args.seed` and fresh pads, and stores them."""
    # The seed fixes the choices; the pad bytes come from the OS.
    scenario = draw_scenario(args.seed)
    pads = draw_pads(scenario)
    for name, pad in pads.items():
        save_pad(name, pad, settings.keys_dir, log=log)
    save_scenario(scenario, settings.keys_dir, log=log)
    # A fresh strict pad has no spent byte, even if an old record is left.
    save_used(0, settings.keys_dir, log=log)
    # A new drawing number: the vault's record of having sealed under the
    # old disk pad no longer matches, so the new pad may seal once.
    save_draw(load_draw(settings.keys_dir, log=log) + 1, settings.keys_dir, log=log)

    write_line(f"Pads drawn for seed {args.seed}")
    # Sizes only: a pad's bytes are the secret.
    for name, pad in pads.items():
        labelled(name, f"{len(pad)} bytes", width=16)
    labelled("short key", f"{scenario.repeat_length} bytes long", width=16)
    labelled(
        "stored",
        "in the key store, readable by alice, bob, the vault and the checks, "
        "never by eve",
        width=16,
    )
