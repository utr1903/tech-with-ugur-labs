"""Lecture: the patch, with both ways of cutting it into elements.

Five distorted Q4 elements, the interior corners 5 to 8 inside the
rectangle with corners 1 to 4. The right panel cuts each Q4 along its
first diagonal into two T3. Node positions are the mesh's own, drawn
with z downwards, so the counter-clockwise node order of (x, z) looks
clockwise on the page.
"""

from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure

from app.figures.drawing import dots, down_canvas, outline
from app.figures.parts import BLUE, ORANGE, SMALL_POINTS, WIDTH_INCHES, label
from app.numeric.mesh import patch_mesh

WIDE = 14.0
HIGH = 6.2
# Page units per metre of the patch.
SCALE = 22.0
ORIGINS = {"q4": (1.0, 1.9), "t3": (7.8, 1.9)}
TITLES = {"q4": "five Q4 elements", "t3": "ten T3 elements"}
TINTS = ("#CFE4F3", "#F6D9C7")
# Page offset of each interior node's number from its node.
INTERIOR_OFFSETS = {5: (-0.5, 0.1), 6: (-0.3, -0.35), 7: (-0.3, -0.35), 8: (0.0, 0.42)}


def _page(element: str, node: np.ndarray) -> tuple[float, float]:
    """Returns the page position of a node of the patch."""
    ox, oz = ORIGINS[element]
    return float(ox + SCALE * node[0]), float(oz + SCALE * node[1])


def draw_patch() -> Figure:
    """Draws the Q4 patch and the T3 patch with their node numbers."""
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, HIGH)
    for element in ("q4", "t3"):
        mesh = patch_mesh(element)
        page = [_page(element, node) for node in mesh.nodes]
        for k, nodes in enumerate(mesh.elements, start=1):
            tint = TINTS[(k - 1) % 2] if element == "t3" else TINTS[0]
            outline(axis, [page[a] for a in nodes], f"{element}-{k}", fill=tint)
            if element == "q4":
                centre = np.mean([page[a] for a in nodes], axis=0)
                label(
                    axis,
                    float(centre[0]),
                    float(centre[1]),
                    rf"$e_{{{k}}}$",
                    points=SMALL_POINTS,
                    colour=ORANGE,
                    gid=f"element-q4-{k}",
                )
        dots(axis, page, f"nodes-{element}", colour=BLUE)
        for number, (x, z) in enumerate(page, start=1):
            # Corners outside the patch; interior nodes where no edge runs:
            # 5 to the left, 6 and 7 up and to the left, 8 straight below.
            dx, dz = (
                (
                    -0.4 if x - ORIGINS[element][0] < 1.0 else 0.4,
                    -0.4 if z - ORIGINS[element][1] < 1.0 else 0.4,
                )
                if number <= 4
                else INTERIOR_OFFSETS[number]
            )
            label(
                axis,
                x + dx,
                z + dz,
                f"${number}$",
                points=SMALL_POINTS,
                gid=f"node-{element}-{number}",
            )
            if number > 4:
                axis.texts[-1].set_bbox(
                    {
                        "boxstyle": "round,pad=0.1",
                        "facecolor": "white",
                        "edgecolor": "none",
                    }
                )
        label(axis, ORIGINS[element][0] + SCALE * 0.12, 0.8, TITLES[element])
    label(
        axis,
        WIDE / 2,
        5.75,
        r"corners 1 to 4, interior 5 to 8; $z$ points down,"
        " so the numbering looks clockwise",
        points=SMALL_POINTS,
    )
    return figure
