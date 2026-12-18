"""Tests for the answer key's source text and its writer."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.cases.model import Case
from app.errors import ExportError
from app.key.export import write_key
from app.key.source import module_name, module_source, registry_source
from app.logging_setup import Logger
from app.solve.model import Solution

Solved = tuple[tuple[Case, Solution], ...]


def test_module_names_drop_the_bar_theory() -> None:
    # Property: bars have one theory so it is not in the name; beams carry it.
    assert module_name("bar-tip-force", "bar") == "bar_tip_force"
    assert (
        module_name("beam-cantilever-tip-force", "timoshenko")
        == "beam_cantilever_tip_force_timoshenko"
    )
    assert module_name("beam-simple-uniform", "euler-bernoulli").endswith(
        "_euler_bernoulli"
    )


def test_every_module_compiles_and_the_midspan_one_says_which_side(
    solved: Solved,
) -> None:
    # Property: each module is valid Python; a jump in V is documented.
    for case, solution in solved:
        text = module_source(case, solution)
        compile(text, module_name(case.name, solution.theory), "exec")
        assert text.endswith("\n")
        assert ("returns the right-hand value" in text) == (
            case.name == "beam-simple-midspan-force"
        )
    compile(registry_source(solved), "registry", "exec")


def test_only_the_taper_states_its_range_and_alpha_zero_is_excluded(
    solved: Solved,
) -> None:
    # Property: the tapered bar's module says 0 < alpha < 1, since its u divides
    # by alpha; no other module mentions alpha.
    for case, solution in solved:
        text = module_source(case, solution)
        assert ("0 < alpha < 1" in text) == (case.name == "bar-taper-tip-force")
        assert "0 <= alpha" not in text


def test_writing_twice_gives_identical_bytes(
    tmp_path: Path, solved: Solved, log: Logger
) -> None:
    # Property: the same solutions always give the same files, byte for byte.
    first = write_key(solved, tmp_path, log=log)
    bytes_first = [p.read_bytes() for p in first]
    second = write_key(solved, tmp_path, log=log)
    assert first == second
    assert [p.read_bytes() for p in second] == bytes_first
    assert len(first) == 17
    assert list(first) == sorted(first)


def test_a_stale_module_is_removed(tmp_path: Path, solved: Solved, log: Logger) -> None:
    # Property: a module no solution owns any more does not linger.
    write_key(solved, tmp_path, log=log)
    (tmp_path / "old.py").write_text("x = 1\n")
    write_key(solved, tmp_path, log=log)
    assert not (tmp_path / "old.py").exists()
    assert not list(tmp_path.glob(".*.tmp"))


def test_an_unwritable_target_is_an_export_error(
    tmp_path: Path, solved: Solved, log: Logger
) -> None:
    # Property: a target that is a file raises ExportError, not a bare OSError.
    blocker = tmp_path / "file"
    blocker.write_text("")
    with pytest.raises(ExportError):
        write_key(solved, blocker, log=log)


def test_a_folder_of_foreign_python_files_is_refused(
    tmp_path: Path, solved: Solved, log: Logger
) -> None:
    # Property: pointing the writer at a source folder wipes nothing.
    (tmp_path / "mine.py").write_text("x = 1\n")
    (tmp_path / "__init__.py").write_text('"""My package."""\n')
    with pytest.raises(ExportError, match="not a generated answer key"):
        write_key(solved, tmp_path, log=log)
    assert (tmp_path / "mine.py").read_text() == "x = 1\n"
    # A folder with other files only, and a previous key, are both fine.
    other = tmp_path / "other"
    other.mkdir()
    (other / "notes.txt").write_text("keep")
    write_key(solved, other, log=log)
    write_key(solved, other, log=log)
