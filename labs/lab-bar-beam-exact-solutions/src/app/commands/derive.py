"""Prints the full derivation of one solved load case.

app derive <case> [--theory T] [--format text|latex]
"""

from __future__ import annotations

import argparse

from app.cases.catalogue import case_named, solve_case, theories_of
from app.commands.render import Subparsers
from app.errors import CaseError
from app.logging_setup import Logger
from app.output import write_line
from app.render.latex import render_latex
from app.render.text import render_text
from app.settings import Settings

# Format name -> renderer; the keys are the values `--format` accepts.
FORMATS = {"text": render_text, "latex": render_latex}


def register(subparsers: Subparsers) -> None:
    """Adds the `derive` command to the entrypoint's parser."""
    parser = subparsers.add_parser("derive", help="Print one derivation step by step")
    parser.add_argument("case", help="a name from `app cases`")
    # No argparse `choices`: the lab's own error line lists the valid values.
    parser.add_argument(
        "--theory", default=None, help="bar, euler-bernoulli, timoshenko"
    )
    parser.add_argument("--format", default="text", help="text or latex")
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Solves the case and prints its derivation in the chosen format."""
    case = case_named(args.case)
    if args.format not in FORMATS:
        valid = ", ".join(FORMATS)
        raise CaseError(f"unknown format {args.format!r}; valid formats: {valid}")
    # A bar has one theory and a beam defaults to the first.
    theory = args.theory or theories_of(case)[0]
    log.info(
        "Deriving.",
        case=case.name,
        theory=theory,
        format=args.format,
        output_dir=str(settings.output_dir),
    )
    solution = solve_case(case, theory, log=log)
    for block in FORMATS[args.format](case, solution):
        write_line(block)
