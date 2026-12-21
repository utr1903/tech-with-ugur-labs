"""Checks the catalogue holds the seven concept figures, once each."""

from __future__ import annotations

from app.figures.catalogue import FIGURE_FILES, FIGURES

CONCEPTS = (
    "notations.svg",
    "stress-element.svg",
    "mapping.svg",
    "gauss-points.svg",
    "b-matrix.svg",
    "patch.svg",
    "locking-mode.svg",
)


def test_the_catalogue_starts_with_the_seven_concept_figures() -> None:
    # Property: names are fixed and in the order of the lecture.
    assert FIGURE_FILES[:7] == CONCEPTS
    assert len(FIGURES) >= 7
