from __future__ import annotations

from pathlib import Path

from app.conftest import make_record
from app.metrics.sections import wrote


def test_wrote_links_a_skill_file_that_is_there(tmp_path: Path) -> None:
    rec = make_record("full-cold", agent_created_skills=["triage"])
    skill = tmp_path / "runs" / "full-cold" / "r1" / "skills" / "triage" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: triage\n---\n")

    lines = wrote([rec], tmp_path)

    assert (
        "- **full-cold** (r1): "
        "[triage](runs/full-cold/r1/skills/triage/SKILL.md)" in lines
    )


def test_wrote_names_a_skill_whose_file_is_not_there(tmp_path: Path) -> None:
    rec = make_record("full-cold", agent_created_skills=["triage"])

    lines = wrote([rec], tmp_path)

    assert "- **full-cold** (r1): `triage` (file not in this folder)" in lines


def test_wrote_says_nothing_copied_without_skills(tmp_path: Path) -> None:
    rec = make_record("full-cold", agent_created_skills=[])

    assert "- **full-cold** (r1): nothing copied" in wrote([rec], tmp_path)
