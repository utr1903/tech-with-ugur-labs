"""`make figures`: draws the README's figures of the three ciphers.

The figures show the hand examples, computed by the lab's own ciphers,
never typed in. The files come out the same on every run, so the
end-to-end check compares them with the copies in images/.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled
from app.figures.catalogue import FIGURES
from app.figures.svg import write_svg
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app figures` to the parser."""
    parser = subparsers.add_parser(
        "figures", help="draw the README's figures of the three ciphers"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws every figure into the output folder and names each file."""
    log.info("Drawing figures...", command=args.command)
    write_line("Figures of the hand examples, drawn by the lab's own ciphers")
    for name, draw in FIGURES:
        path = settings.output_dir / name
        write_svg(draw(), path, log=log)
        labelled("figure", str(path))
