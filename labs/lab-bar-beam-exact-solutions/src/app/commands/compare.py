"""Compares Euler-Bernoulli and Timoshenko over the slenderness L/h.

app compare
"""

from __future__ import annotations

import argparse

from app.cases.catalogue import CASES
from app.commands.render import Subparsers, heading
from app.compare.forces import forces_agree
from app.compare.slenderness import propped_reaction_rows, ratio_rows
from app.compare.verify import ensure_comparison
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `compare` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "compare", help="Compare the two beam theories over the slenderness"
    )
    parser.set_defaults(run=run)


def _table(
    title: str, columns: tuple[str, str, str], rows: list[tuple[float, float, float]]
) -> None:
    """Writes a titled table of L/h and two numbers, four decimals each."""
    heading(title)
    write_line(f"  {columns[0]:>5}  {columns[1]:>12}  {columns[2]:>12}")
    for first, second, third in rows:
        write_line(f"  {first:>5g}  {second:>12.4f}  {third:>12.4f}")
    write_line()


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints the ratio table, the reaction table and the force agreement."""
    log.info("Comparing.", output_dir=str(settings.output_dir))
    ratios = ratio_rows(log=log)
    reactions = propped_reaction_rows(log=log)
    agreement = {
        case.name: forces_agree(case, log=log)
        for case in CASES
        if case.structure == "beam"
    }
    _table(
        "Tip deflection ratio w_T(L) / w_EB(L), cantilever with a tip force",
        ("L/h", "solved", "closed form"),
        [(r.slenderness, r.solved, r.closed_form) for r in ratios],
    )
    _table(
        "Propped beam reaction R_L / (q L), Timoshenko",
        ("L/h", "solved", "by formula"),
        [(r.slenderness, r.solved, r.by_formula) for r in reactions],
    )
    heading("Shear force V and bending moment M in the two theories")
    for name, agrees in agreement.items():
        verdict = "agree in both" if agrees else "differ in the two"
        write_line(f"{name}: V and M {verdict} theories")
    # Raised after printing so the reader sees the numbers that failed.
    ensure_comparison(ratios, reactions, agreement)
