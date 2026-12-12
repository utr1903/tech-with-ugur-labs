"""`make report`, the lecture's closing step: a plot and a table to read.

Run as the verifier, which sees the keys and the message source and
has no network. It writes the index-of-coincidence plot and the table
of how much traffic each break needs into the output folder.
"""

from __future__ import annotations

import argparse
import random

from app.ciphers.alphabet import to_symbols
from app.commands.render import Subparsers, labelled
from app.keys.generate import KeySet
from app.keys.messages import read_source, select_messages
from app.keys.store import has_sent, load_keys, load_sent
from app.logging_setup import Logger
from app.report.plot import write_index_plot, write_sweep_table
from app.report.sweep import SIZES, run_sweep
from app.settings import Settings
from app.stats.english import load_english
from app.tuning import MESSAGE_COUNT, MESSAGE_LETTERS
from app.verify.theory import index_experiment

PLOT_FILE = "index-of-coincidence.png"
TABLE_FILE = "sweep.md"


def register(subparsers: Subparsers) -> None:
    """Adds `app report` to the parser."""
    parser = subparsers.add_parser("report", help="plot the index, tabulate the sweep")
    parser.set_defaults(run=run)


def _index_plaintext(source: str, keys: KeySet, settings: Settings, log: Logger) -> str:
    """Returns the Vigenere session's plaintext, as the verifier measures it."""
    # Prefer what alice really sent; the report must not need that step,
    # so otherwise cut the same messages again (same seed, same label).
    if has_sent("vigenere", settings.keys_dir):
        return "".join(load_sent("vigenere", settings.keys_dir, log=log).messages)
    return "".join(
        select_messages(
            source,
            seed=keys.seed,
            cipher="vigenere",
            count=MESSAGE_COUNT,
            letters=MESSAGE_LETTERS,
        )
    )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Writes the plot and the sweep table for the current session."""
    log.info("Reporting...", command=args.command)
    # Keys first: with none stored the error names the step to run.
    keys = load_keys(settings.keys_dir, log=log)
    source = read_source(settings.messages_file)
    english = load_english(settings.statistics_file, log=log)
    # The same experiment, and the same generator, the verifier asserts.
    plaintext = _index_plaintext(source, keys, settings, log)
    points = index_experiment(
        to_symbols(plaintext), rng=random.Random(f"{keys.seed}:index")
    )
    plot = settings.output_dir / PLOT_FILE
    write_index_plot(points, english.index, plot, log=log)
    # The sweep reruns each network attack on sessions of growing size.
    rows = run_sweep(source, english, keys, sizes=SIZES, log=log)
    table = settings.output_dir / TABLE_FILE
    write_sweep_table(
        rows, table, seed=keys.seed, key_length=len(keys.vigenere), log=log
    )
    labelled("plot", str(plot))
    labelled("table", str(table))
