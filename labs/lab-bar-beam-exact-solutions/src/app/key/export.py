"""Lecture step 7: writing the answer key to a folder.

`make key` calls this to produce the package that is committed as
`src/answer_key/`; the same bytes come out on every run.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from app.cases.model import Case
from app.errors import ExportError
from app.key.signs import GENERATED_MARK
from app.key.source import module_name, module_source, registry_source
from app.logging_setup import Logger
from app.solve.model import Solution


def _write_atomically(path: Path, text: str) -> None:
    """Writes through a temporary name, then renames, so no half file is left."""
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _refuse_foreign(directory: Path) -> None:
    """Refuses a folder that holds Python files the key did not generate."""
    if not any(directory.glob("*.py")):
        return
    registry = directory / "__init__.py"
    first = ""
    if registry.is_file():
        first = registry.read_text(encoding="utf-8").partition("\n")[0]
    if GENERATED_MARK not in first:
        raise ExportError(
            f"{directory} holds Python files that are not a generated answer key; "
            "choose an empty folder or a previous key's folder"
        )


def write_key(
    pairs: Sequence[tuple[Case, Solution]], directory: Path, *, log: Logger
) -> tuple[Path, ...]:
    """Writes one module per solution and the registry; returns the paths, sorted."""
    log.info("Writing answer key...", directory=str(directory), solutions=len(pairs))
    try:
        # Every text exists before anything is deleted, so a failure to
        # print a solution leaves the previous key untouched.
        texts = {
            f"{module_name(case.name, solution.theory)}.py": module_source(
                case, solution
            )
            for case, solution in pairs
        }
        texts["__init__.py"] = registry_source(pairs)
        directory.mkdir(parents=True, exist_ok=True)
        _refuse_foreign(directory)
        # A solution that was renamed or removed must not linger.
        for stale in directory.glob("*.py"):
            stale.unlink()
        for name, text in texts.items():
            _write_atomically(directory / name, text)
    except OSError as err:
        log.exception("Writing answer key failed.", directory=str(directory))
        raise ExportError(f"cannot write the answer key to {directory}: {err}") from err
    except Exception:
        log.exception("Writing answer key failed.", directory=str(directory))
        raise
    log.info("Writing answer key succeeded.", files=len(texts))
    return tuple(sorted(directory / name for name in texts))
