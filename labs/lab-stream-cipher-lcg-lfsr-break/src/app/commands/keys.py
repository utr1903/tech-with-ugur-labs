"""Before step 1 of the lecture, `make keys`: draw every generator key and the scenario.

Run as alice. The keys come from the operating system's random source
and are written to the key store, which only the sender, the receiver,
the vault and the checks can read. Their numbers are never printed, only
what family each is and how many bits it holds.
"""

from __future__ import annotations

import argparse
import secrets

from app.commands.render import Subparsers, labelled
from app.generators.lcg import MAX_MODULUS, LcgKey
from app.generators.lfsr import LfsrKey
from app.keys.draw import KEY_NAMES, draw_keys
from app.keys.scenario import draw_scenario, parse_seed
from app.keys.store import (
    load_draw,
    save_draw,
    save_key,
    save_scenario,
    save_used,
)
from app.keystream.generator import GeneratorKey
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings

# Width of the name column, wide enough for the longest key name.
_NAME_WIDTH = 17


def register(subparsers: Subparsers) -> None:
    """Adds `app keys --seed N` to the parser."""
    parser = subparsers.add_parser("keys", help="draw the keys and the scenario")
    # Read as text and checked in `run`, so a bad seed is one reader line.
    parser.add_argument("--seed", required=True)
    parser.set_defaults(run=run)


def describe(key: GeneratorKey) -> str:
    """Says a key's family and size in bits, and nothing of its value."""
    if isinstance(key, LcgKey):
        # alpha, beta and rho_0 are 32 bits each; a secret modulus mu adds
        # 32 more. The public modulus 2^32 is not part of the key.
        if key.modulus == MAX_MODULUS:
            return "LCG, public modulus, 96 bits (alpha, beta, rho_0)"
        return "LCG, secret modulus, 128 bits (mu, alpha, beta, rho_0)"
    if isinstance(key, LfsrKey):
        # tau_1 .. tau_L and sigma_0 .. sigma_{L-1}: 2L bits.
        return f"LFSR, {2 * key.length} bits (2L: taps and state)"
    return f"control, {8 * len(key.secret)} bits (SHA-256 key)"


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws the scenario for `args.seed` and fresh keys, and stores them."""
    # The seed fixes the choices; the key numbers come from the OS. It
    # is checked before anything is drawn or written.
    seed = parse_seed(args.seed)
    scenario = draw_scenario(seed)
    keys = draw_keys(scenario, secrets.token_bytes)
    for name, key in keys.items():
        save_key(name, key, settings.keys_dir, log=log)
    save_scenario(scenario, settings.keys_dir, log=log)
    # Fresh keys have spent no keystream, even if an old record is left.
    for name in KEY_NAMES:
        save_used(name, 0, settings.keys_dir, log=log)
    # A new drawing number: the vault's record of having sealed under the
    # old disk keys no longer matches, so the new keys may seal once.
    save_draw(load_draw(settings.keys_dir, log=log) + 1, settings.keys_dir, log=log)

    write_line(f"Keys drawn for seed {seed}")
    # Family and size only: the numbers of a key are the secret.
    for name, key in keys.items():
        labelled(name, describe(key), width=_NAME_WIDTH)
    labelled("LFSR length", f"L = {scenario.lfsr_length}", width=_NAME_WIDTH)
    labelled(
        "stored",
        "in the key store, readable by alice, bob, the vault and the checks, "
        "never by eve",
        width=_NAME_WIDTH,
    )
