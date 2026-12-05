"""Parse and judge the JSON lines that the isolation probe prints."""

from __future__ import annotations

import json
from collections.abc import Collection, Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class ProbeLine:
    """One probe check: ok=True held, ok=False leaked, ok=None skipped or info."""

    check: str
    ok: bool | None
    detail: str


def _line(raw: str) -> ProbeLine | None:
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    check, ok, detail = parsed.get("check"), parsed.get("ok"), parsed.get("detail")
    if not isinstance(check, str) or not (ok is None or isinstance(ok, bool)):
        return None
    return ProbeLine(check=check, ok=ok, detail=str(detail or ""))


def parse_probe(text: str) -> tuple[ProbeLine, ...]:
    """Every well-formed probe line in `text`; anything else is ignored."""
    lines = (_line(raw.strip()) for raw in text.splitlines())
    return tuple(line for line in lines if line is not None)


def evaluate(lines: Iterable[ProbeLine], *, required: Collection[str]) -> list[str]:
    """The ids that failed: any ok=False, and any required id never proven true.

    ok=None never fails on its own: informational checks report it. A
    required id that only ever came back None (skipped) was not proven, so
    it counts as missing.
    """
    lines = tuple(lines)
    failed = [line.check for line in lines if line.ok is False]
    proven = {line.check for line in lines if line.ok is True}
    missing = [check for check in sorted(required) if check not in proven]
    return list(dict.fromkeys(failed + missing))
