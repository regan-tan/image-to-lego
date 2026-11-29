"""Exact nominal contracts for the offline V8.17 candidates."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from app.conversion import ldraw_importer
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import apply_colour
from app.conversion.v87_refinement import _placement
from app.conversion.v88_fixture import Connector
from app.conversion.v88_pose import IDENTITY, PhysicalPlacement, Pose
from app.conversion.v817_lateral import lateral_part, stud_sweep, validate_addition
from app.conversion.v817_screening import (
    CAP_BODIES,
    box_counts,
    lateral_pairs,
    material_cells,
    rectangular_permission,
    rectangular_translations,
    shaped_body,
)

PALETTE = {key: {"ldraw:0"} for key in ("4070", "87087", "3005")}


def _case(
    family: str = "4070",
) -> tuple[AssemblyIndex, np.ndarray, tuple[PhysicalPlacement, PhysicalPlacement]]:
    allowed = np.ones((6, 6, 8), dtype=bool)
    color = REFINEMENT_COLORS_BY_KEY["black"]
    base = apply_colour(_placement("3024", (2, 2, 0)), color)
    index = AssemblyIndex.build((base,), allowed, expanded=True)
    anchor, exterior, _ = next(
        row
        for row in lateral_pairs(family, "3005", (50, 30, 20))
        if row[0].pose == Pose((40, 40, 8))
    )
    return (
        index,
        allowed,
        (replace(anchor, color_id="ldraw:0"), replace(exterior, color_id="ldraw:0")),
    )


@pytest.mark.parametrize("family, point", [("4070", (50, 44, 22)), ("87087", (50, 40, 22))])
def test_exact_lateral_pair_independently_replays(family: str, point: tuple[int, int, int]) -> None:
    index, allowed, pair = _case(family)
    first = validate_addition(pair, index, allowed, PALETTE, subject_cap=3)
    assert first == validate_addition(
        pair, index, allowed, PALETTE, subject_cap=3, independent_scan=True
    )
    _, mechanics = first
    assert mechanics["uprightEngagement"] == {"retainedOwner": 0, "pointLdu": (50, 50, 8)}
    assert mechanics["lateralEngagement"] == {"pointLdu": point, "studDirection": (0, -1, 0)}
    assert "3005.dat" in pair[1].type_one()
    assert pair[1].pose.rotation != IDENTITY


@pytest.mark.parametrize(
    "translation, reason",
    [((41, 44, 12), "exactly oppose"), ((40, 45, 12), "body collision")],
)
def test_misalignment_and_body_overlap(translation: tuple[int, int, int], reason: str) -> None:
    index, allowed, (anchor, exterior) = _case()
    malformed = replace(exterior, pose=Pose(translation, exterior.pose.rotation))
    with pytest.raises(ValueError, match=reason):
        validate_addition((anchor, malformed), index, allowed, PALETTE, subject_cap=3)


def test_rejects_unreviewed_interfaces_colours_and_orientation() -> None:
    _, _, (anchor, exterior) = _case()
    with pytest.raises(ValueError, match="identity"):
        lateral_part(replace(anchor, ldraw_id="3005"), PALETTE)
    with pytest.raises(ValueError, match="colour"):
        lateral_part(replace(anchor, color_id="ldraw:99"), PALETTE)
    with pytest.raises(ValueError, match="receiver"):
        lateral_part(
            replace(anchor, part_id="99207", ldraw_id="99207"), PALETTE | {"99207": {"ldraw:0"}}
        )
    with pytest.raises(ValueError, match="sideways"):
        lateral_part(replace(exterior, pose=Pose(exterior.pose.translation)), PALETTE)


def test_requires_upright_ground_path_and_rejects_cap_or_protected_space() -> None:
    index, allowed, pair = _case()
    snapshot = index.owners.copy(), dict(index.placements)
    with pytest.raises(ValueError, match="part cap"):
        validate_addition(pair, index, allowed, PALETTE, subject_cap=2)
    restricted = allowed.copy()
    restricted[2, 1, 1] = False
    with pytest.raises(ValueError, match="strict material"):
        validate_addition(pair, index, restricted, PALETTE, subject_cap=3)
    with pytest.raises(ValueError, match="upright anchor"):
        validate_addition(pair, AssemblyIndex.build((), allowed), allowed, PALETTE, subject_cap=3)
    assert np.array_equal(snapshot[0], index.owners)
    assert snapshot[1] == index.placements


def test_stud_on_disconnected_upright_stock_does_not_anchor_a_lateral_leaf() -> None:
    _, allowed, pair = _case()
    color = REFINEMENT_COLORS_BY_KEY["black"]
    floating = apply_colour(_placement("3024", (2, 2, 1)), color)
    index = AssemblyIndex.build((floating,), allowed, expanded=True)
    shifted = tuple(
        replace(
            p,
            pose=Pose(
                (p.pose.translation[0], p.pose.translation[1], p.pose.translation[2] + 8),
                p.pose.rotation,
            ),
        )
        for p in pair
    )
    with pytest.raises(ValueError, match="no ascending path"):
        validate_addition((shifted[0], shifted[1]), index, allowed, PALETTE, subject_cap=3)


def test_offline_clockwise_winding_preserves_child_and_legacy_modes(tmp_path: Path) -> None:
    child = tmp_path / "child.dat"
    child.write_text("0 BFC CERTIFY CCW\n3 16 0 0 0 1 0 0 0 1 0\n", encoding="ascii")
    root = tmp_path / "clockwise.dat"
    root.write_text(
        "0 BFC CERTIFY CW\n3 16 0 0 0 0 1 0 1 0 0\n1 16 0 0 1 1 0 0 0 1 0 0 0 1 child.dat\n",
        encoding="ascii",
    )
    triangles: list[tuple[ldraw_importer.Point, ldraw_importer.Point, ldraw_importer.Point]] = []
    legacy = triangles.copy()
    ldraw_importer._read_file(
        tmp_path,
        root,
        ldraw_importer.IDENTITY,
        ldraw_importer.ORIGIN,
        False,
        (),
        triangles,
        honor_declared_winding=True,
    )
    ldraw_importer._read_file(
        tmp_path, root, ldraw_importer.IDENTITY, ldraw_importer.ORIGIN, False, (), legacy
    )
    assert triangles[0] == ((0, 0, 0), (1, 0, 0), (0, 1, 0))
    assert legacy[0] == ((0, 0, 0), (0, 1, 0), (1, 0, 0))
    assert triangles[1] == legacy[1]


def test_stud_clearance_uses_axis_and_rejects_a_real_obstruction() -> None:
    assert stud_sweep(Connector((50, 44, 22), (0, -1, 0), True)) == ((44, 40, 16), (56, 44, 28))
    _, allowed, pair = _case()
    color = REFINEMENT_COLORS_BY_KEY["black"]
    stock = tuple(apply_colour(_placement("3024", (2, 0, z)), color) for z in range(4)) + (
        apply_colour(_placement("3024", (2, 2, 0)), color),
    )
    index = AssemblyIndex.build(stock, allowed, expanded=True)
    with pytest.raises(ValueError, match="stud/body clearance"):
        validate_addition(pair, index, allowed, PALETTE, subject_cap=7)


def test_partial_material_and_integral_grid_match_direct_enumeration() -> None:
    _, allowed, (anchor, exterior) = _case()
    mask = ~allowed
    mask[2, 1, 2] = True
    box = CAP_BODIES["3005"]
    poses = rectangular_translations(box, exterior.pose.rotation, (50, 30, 20), step=(5, 5, 2))
    _, legal = rectangular_permission(box, exterior.pose.rotation, poses, box_counts(mask))
    for t, passed in zip(poses, legal, strict=True):
        pose = Pose((int(t[0]), int(t[1]), int(t[2])), exterior.pose.rotation)
        expected = all(
            all(0 <= a < n for a, n in zip(c, mask.shape, strict=True)) and not mask[c]
            for c in material_cells(box, pose)
        )
        assert bool(passed) == expected
    body, prisms = shaped_body("41769")
    cells = set(material_cells(body, Pose((0, 0, 0)), prisms))
    assert (3, 1, 0) in cells  # A diagonal sliver still occupies positive volume.
    assert (0, 2, 0) not in cells
    assert lateral_part(anchor, PALETTE).bodies[0].high[2] == 12
