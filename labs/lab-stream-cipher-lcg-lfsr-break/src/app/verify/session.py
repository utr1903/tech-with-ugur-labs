"""`make verify`: every target that has findings, compared in lecture order.

A target whose break has not run is "not run" and nothing of its truth is
read. A target whose inputs cannot be read (a damaged finding, a missing
sent record) becomes one row that does not match, naming the problem, and
the other targets are still compared.
"""

from __future__ import annotations

from app.attacks.control_trace import ControlFinding
from app.attacks.disk_break import DiskFinding
from app.attacks.findings import TARGETS
from app.attacks.wire_break import WireFinding
from app.errors import LabError, VerificationError
from app.logging_setup import Logger
from app.settings import Settings
from app.verify.control import control_result
from app.verify.disk import disk_result
from app.verify.report import Check, TargetResult, VerifyReport, not_run
from app.verify.truth import (
    finding_text,
    has_finding,
    load_control,
    load_disk,
    load_found,
    load_wire,
)
from app.verify.wire import WIRE_TARGETS, wire_result

# The name of the one row of a target whose inputs could not be read.
INPUTS_ROW = "inputs"


def _judge(target: str, settings: Settings, log: Logger) -> TargetResult:
    """Loads one target's finding and truth and compares them."""
    found = load_found(target, settings, log=log)
    if target in WIRE_TARGETS and isinstance(found, WireFinding):
        return wire_result(target, load_wire(target, settings, log=log), found)
    if target == "disk" and isinstance(found, DiskFinding):
        return disk_result(load_disk(settings, log=log), found)
    if target == "control" and isinstance(found, ControlFinding):
        # The file's own text too: it is searched for key material.
        text = finding_text(target, settings)
        return control_result(load_control(settings, log=log), found, text)
    raise VerificationError(f"the {target} finding is of another kind")


def _unreadable(target: str, err: LabError) -> TargetResult:
    """One row that does not match, saying which input could not be read."""
    return TargetResult(
        target, (Check(target, INPUTS_ROW, "readable", str(err), False),), (), ran=True
    )


def verify_all(settings: Settings, *, log: Logger) -> VerifyReport:
    """Compares every target that has a findings file with the truth."""
    try:
        log.info("Verifying findings...")
        results: list[TargetResult] = []
        for target in TARGETS:
            # No findings file: the break has not run, so nothing is compared.
            if not has_finding(target, settings):
                results.append(not_run(target))
                continue
            try:
                results.append(_judge(target, settings, log))
            except LabError as err:
                # The message names a file or a step, never a key's value.
                log.warning("Comparison could not run.", target=target, reason=str(err))
                results.append(_unreadable(target, err))
        report = VerifyReport(tuple(results))
    except Exception:
        log.exception("Verifying findings failed.")
        raise
    else:
        # Counts only: the rows themselves may hold key values.
        log.info(
            "Verifying findings succeeded.",
            checks=len(report.checks),
            passed=report.passed,
            not_run=len(report.not_run),
        )
        return report
