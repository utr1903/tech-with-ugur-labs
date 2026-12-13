"""`make report`, the lecture's closing step: a plot and a table to read.

Run as the verifier, which sees the message source and has no network.
It measures how well the column solve does as more messages share one
pad, and writes a plot and a table into the output folder.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled
from app.keys.messages import read_source
from app.keys.store import load_scenario
from app.logging_setup import Logger
from app.report.plot import PLOT_FILE, TABLE_FILE, write_sweep_plot, write_sweep_table
from app.report.sweep import run_sweep
from app.settings import Settings
from app.stats.english import load_english


def register(subparsers: Subparsers) -> None:
    """Adds `app report` to the parser."""
    parser = subparsers.add_parser("report", help="plot accuracy against messages")
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Writes the plot and the sweep table for the stored seed."""
    log.info("Reporting...", command=args.command)
    # The scenario first: with none stored the error names the step to run.
    seed = load_scenario(settings.keys_dir, log=log).seed
    source = read_source(settings.messages_file)
    english = load_english(settings.statistics_file, log=log)
    rows = run_sweep(source, english.bytes_model, seed=seed)
    plot = settings.output_dir / PLOT_FILE
    table = settings.output_dir / TABLE_FILE
    write_sweep_plot(rows, plot, log=log)
    write_sweep_table(rows, table, seed=seed, log=log)
    labelled("plot", str(plot))
    labelled("table", str(table))
