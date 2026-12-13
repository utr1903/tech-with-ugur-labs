"""Checks that Eve's code cannot reach anything but the capture and the disk."""

from __future__ import annotations

import ast
from pathlib import Path

# The app package: commands -> app.
_APP = Path(__file__).resolve().parents[1]

# The truth Eve must never import, and the modules that would give her a
# clock or entropy. Everything she knows comes from what she read.
_FORBIDDEN = ("app.keys", "secrets", "random", "time", "datetime", "uuid")


def _module_file(name: str) -> Path | None:
    """Returns the source file of an `app.*` module, or None for others."""
    if not name.startswith("app."):
        return None
    path = _APP.joinpath(*name.split(".")[1:])
    for candidate in (path.with_suffix(".py"), path / "__init__.py"):
        if candidate.is_file():
            return candidate
    return None


def _imports(path: Path) -> set[str]:
    """Returns every module named in an import statement of `path`."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.add(node.module)
            # `from app.x import y` may name the module app.x.y itself.
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def _eve_sources() -> list[Path]:
    """Eve's own code: the attacks and the break commands, tests excluded."""
    files = [*(_APP / "attacks").glob("*.py"), *_APP.glob("commands/break*.py")]
    return [
        f for f in files if not f.name.endswith("_test.py") and f.name != "conftest.py"
    ]


def _reachable(start: list[Path]) -> set[str]:
    """Returns every module imported from `start`, following `app.*` imports."""
    seen: set[str] = set()
    todo = list(start)
    done: set[Path] = set()
    while todo:
        path = todo.pop()
        if path in done:
            continue
        done.add(path)
        for name in _imports(path):
            seen.add(name)
            found = _module_file(name)
            if found is not None:
                todo.append(found)
    return seen


def test_eve_never_imports_the_keys_or_a_clock_or_entropy() -> None:
    # Property: nothing Eve runs, directly or through what it imports,
    # names the key store, the scenario, the sent record, randomness or time.
    sources = _eve_sources()
    assert any(f.name == "break_lcg.py" for f in sources)
    assert any(f.name == "break_lfsr.py" for f in sources)
    assert any(f.name == "lfsr_solve.py" for f in sources)
    assert any(f.name == "break_disk.py" for f in sources)
    assert any(f.name == "disk_break.py" for f in sources)
    assert any(f.name == "disk_solve.py" for f in sources)
    assert any(f.name == "break_control.py" for f in sources)
    assert any(f.name == "control_trace.py" for f in sources)
    assert any(f.name == "known_solve.py" for f in sources)
    reachable = _reachable(sources)
    bad = sorted(
        name
        for name in reachable
        if any(name == f or name.startswith(f + ".") for f in _FORBIDDEN)
    )
    assert bad == []


def test_eve_never_reads_the_keys_the_corpus_or_the_sample_folder() -> None:
    # Property: her code never asks the settings for those three places.
    for path in _eve_sources():
        text = path.read_text(encoding="utf-8")
        for field in ("keys_dir", "messages_file", "sample_dir"):
            assert field not in text, f"{path.name} reads {field}"


def test_eve_never_reads_the_seal_record() -> None:
    # Property: she works from the image bytes alone; the vault's seal
    # record and the module that reads it are never named in her code.
    for path in _eve_sources():
        text = path.read_text(encoding="utf-8")
        assert "sealed.json" not in text and "disk_plan" not in text, path.name
