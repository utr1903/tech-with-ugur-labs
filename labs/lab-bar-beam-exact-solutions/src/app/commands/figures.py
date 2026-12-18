"""Draws the README's figures from the lab's own exact solutions.

app figures

The three derivation figures, one figure per load case and the two
comparisons of the beam theories. The files come out the same on every
run, so the end-to-end check compares them with the copies in images/.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, labelled
from app.figures.catalogue import FIGURES
from app.figures.svg import write_svg
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings

HEADING = "Figures of the derivation, the ten load cases and the two beam theories"


def register(subparsers: Subparsers) -> None:
    """Adds the `figures` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "figures", help="Draw the README's figures from the exact solutions"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws every figure into the output folder and names each file."""
    log.info("Drawing figures...", command=args.command)
    write_line(HEADING)
    for name, draw in FIGURES:
        path = settings.output_dir / name
        write_svg(draw(), path, log=log)
        labelled("figure", str(path))
