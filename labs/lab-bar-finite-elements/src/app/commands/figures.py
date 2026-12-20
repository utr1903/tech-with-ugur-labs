"""Lecture: the figures: every picture of the lecture, drawn from the lab's own code.

app figures
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, heading, labelled
from app.figures.catalogue import FIGURES
from app.figures.svg import write_svg
from app.logging_setup import Logger
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `figures` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "figures", help="Draw the lecture's figures into the output folder"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws every figure into the output folder and names each file."""
    log.info("Drawing figures...", command=args.command)
    heading("Figures of the lecture")
    for name, draw in FIGURES:
        path = settings.output_dir / name
        write_svg(draw(), path, log=log)
        labelled("figure", str(path))
