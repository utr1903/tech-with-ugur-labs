"""Lecture: convergence: error tables per element with measured slopes beside theory.

app converge
"""

from __future__ import annotations

import argparse
import time
from collections.abc import Callable

from app.commands.render import Subparsers, heading
from app.commands.solve_format import sig, write_table
from app.logging_setup import Logger
from app.numeric.solve import FeSolution, Problem, solve_problem
from app.output import write_line
from app.settings import Settings
from app.study.rates import (
    ELEMENTS,
    RATE_MESHES,
    Study,
    run_study,
    slopes,
)

CASE = "cantilever-end-shear"
THEORY_L2 = 2
THEORY_ENERGY = 1


def register(subparsers: Subparsers) -> None:
    """Adds the `converge` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "converge", help="Errors and measured slopes on nested meshes"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Solves the rate meshes for both elements and prints each study."""
    del args
    log.info("Measuring convergence.", output_dir=str(settings.output_dir))
    started = time.perf_counter()
    for element in ELEMENTS:
        seconds: list[float] = []
        study = run_study(CASE, element, RATE_MESHES, log=log, solver=_timed(seconds))
        _write_study(study, seconds)
    write_line(f"total time: {time.perf_counter() - started:.1f} s")


def _timed(seconds: list[float]) -> Callable[..., FeSolution]:
    """A solver that appends the duration of each solve to `seconds`."""

    def solve(problem: Problem, *, log: Logger) -> FeSolution:
        """Solves one problem and records how long it took."""
        start = time.perf_counter()
        solution = solve_problem(problem, log=log)
        seconds.append(time.perf_counter() - start)
        return solution

    return solve


def _write_study(study: Study, seconds: list[float]) -> None:
    """Writes the error table and the slopes of one element's study."""
    heading(f"{CASE}: {study.element} elements")
    rows = []
    for result, took in zip(study.results, seconds, strict=True):
        rows.append(
            [
                f"{result.mesh[0]}x{result.mesh[1]}",
                str(result.unknowns),
                sig(result.errors.l2, 4),
                sig(result.errors.energy, 4),
                f"{took:.2f}",
            ]
        )
    write_table(["mesh", "unknowns", "L2 error", "energy error", "solve [s]"], rows)
    write_line()
    pairs = zip(study.results, study.results[1:], strict=False)
    labels = [f"{a.mesh[0]}x{a.mesh[1]} to {b.mesh[0]}x{b.mesh[1]}" for a, b in pairs]
    write_table(
        ["pair", "L2 slope", "theory", "energy slope", "theory"],
        [
            [label, f"{l2:.3f}", str(THEORY_L2), f"{en:.3f}", str(THEORY_ENERGY)]
            for label, (l2, en) in zip(labels, slopes(study), strict=True)
        ],
    )
    write_line()
