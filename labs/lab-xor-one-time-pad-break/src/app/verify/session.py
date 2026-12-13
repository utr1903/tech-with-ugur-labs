"""`make verify`: running every check of one session, in lecture order.

A step that has not run yet makes only its own checks fail, each with
the message of the step to run, so the table is always complete. The
rows of each group are planned in `plans`; this module runs them.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

from app.errors import LabError
from app.logging_setup import Logger
from app.settings import Settings
from app.verify.checks import Check
from app.verify.evidence import Evidence
from app.verify.plans import breaks_plan, control_plan, theory_plan, works_plan


def _guarded(group: str, name: str, make: Callable[[], Check], log: Logger) -> Check:
    """Runs one check; a missing input becomes a FAIL naming the step."""
    try:
        check = make()
    except LabError as err:
        log.warning("Check could not run.", check=name, reason=str(err))
        return Check(name, False, f"not run: {err}", group)
    # The group and name come from the plan, so the table's order and
    # labels live in one place.
    return dataclasses.replace(check, name=name, group=group)


def run_checks(settings: Settings, *, log: Logger) -> tuple[Check, ...]:
    """Runs every check of the current session and returns the verdicts."""
    try:
        log.info("Verifying session...")
        ev = Evidence(settings, log)
        # Lecture order within each group; the groups follow the README.
        groups = (
            ("works", works_plan(ev)),
            ("breaks", breaks_plan(ev)),
            ("control", control_plan(ev)),
            ("theory", theory_plan(ev)),
        )
        checks = tuple(
            _guarded(group, name, make, log)
            for group, plan in groups
            for name, make in plan
        )
    except Exception:
        log.exception("Verifying session failed.")
        raise
    else:
        log.info(
            "Verifying session succeeded.",
            checks=len(checks),
            failed=sum(not c.passed for c in checks),
        )
        return checks
