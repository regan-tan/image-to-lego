from pathlib import Path

import numpy as np
import pytest
from trimesh.creation import box

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.v8_outputs import _ldraw_transform
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts
from app.conversion.v87_refinement import RepairMasks
from app.conversion.v88_fixture import (
    Box,
    Connector,
    aligned_cap,
    placement,
    receiver_source_sections,
    validate_fixture,
)
from app.conversion.v88_migration import geometry_audit, raw_triangles
from app.conversion.v88_pose import (
    HALF_STUD_LDU,
    MM_PER_LDU,
    UPRIGHT,
    Matrix,
    Pose,
    adapt_legacy,
    grid_to_ldu,
)
from app.conversion.v88_regional import (
    _offset_options,
    _offset_rejection,
    _rank,
    _replace_matching_plate,
)


@pytest.mark.parametrize("angle", UPRIGHT)
@pytest.mark.parametrize("part_id", ["3023", "11477", "3040b"])
def test_legacy_pose_equivalence(part_id: str, angle: int) -> None:
    part = eligible_parts(expanded=True)[part_id]
    legacy = BrickPlacement(part, GridPosition(2, 3, 5), angle)
    physical = adapt_legacy(legacy, "ldraw:0")
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    local = (0.5, 0.5, 1.0)
    x, y, z = rotate_part_local(local, frame, angle)
    assert physical.pose.point(grid_to_ldu(local)) == grid_to_ldu((x + 2, y + 3, z + 5))
    assert physical.type_one().split()[2:-1] == _ldraw_transform(legacy).split()


def test_rotation_preserves_handedness_and_converts_before_tilting() -> None:
    tilt: Matrix = ((0, 0, 1), (0, 1, 0), (-1, 0, 0))
    pose = Pose((20, 0, 24), tilt)
    source = grid_to_ldu((0.5, 0, 1))
    assert pose.point(source) == (28, 0, 14)
    assert Connector((0, 0, 0), (0, 0, 1), True).transformed(pose) == Connector(
        (20, 0, 24), (1, 0, 0), True
    )
    with pytest.raises(ValueError, match="proper signed permutation"):
        Pose((0, 0, 0), ((-1, 0, 0), (0, 1, 0), (0, 0, 1)))
    with pytest.raises(ValueError, match="represented exactly"):
        grid_to_ldu((0.001, 0, 0))


def test_jumper_cap_exactly_aligns_and_renders_an_offset() -> None:
    base = placement("3023", Pose((0, 0, 0)))
    jumper = placement("15573", Pose((0, 0, 8)))
    cap = aligned_cap(jumper)
    result = validate_fixture((base, jumper, cap), np.ones((2, 1, 3), bool), (base,), cap=3)
    assert result["connectorEngagements"] == 3
    assert result["connectorEdges"] == 2
    assert result["positiveVolumeBodyCells"] == 6
    assert result["fullBodyCells"] == 4
    assert result["cellCentreBodyCells"] == 5
    assert cap.pose.translation == (HALF_STUD_LDU, 0, 16)
    assert HALF_STUD_LDU * MM_PER_LDU == 4
    assert cap.type_one() == "1 0 20 -24 10 1 0 0 0 1 0 0 0 1 3024.dat"


def test_mixed_fixture_rejects_protection_invalid_support_and_collision() -> None:
    base = placement("3023", Pose((0, 0, 0)))
    jumper = placement("15573", Pose((0, 0, 8)))
    cap = aligned_cap(jumper)
    allowed = np.ones((2, 2, 3), bool)
    assembly = base, jumper, cap
    protected = allowed.copy()
    protected[1, 0, 2] = False
    with pytest.raises(ValueError, match="protected"):
        validate_fixture(assembly, protected, (base,), cap=3)
    with pytest.raises(ValueError, match="Unsupported"):
        validate_fixture(
            (base, jumper, placement("3024", Pose((0, 0, 16)))), allowed, (base,), cap=3
        )
    with pytest.raises(ValueError, match="Unsupported"):
        validate_fixture((base, cap), allowed, (base,), cap=3)
    with pytest.raises(ValueError, match="collision"):
        validate_fixture((*assembly, cap), allowed, (base,), cap=4)
    with pytest.raises(ValueError, match="part cap"):
        validate_fixture(assembly, allowed, (base,), cap=2)
    with pytest.raises(ValueError, match="query budget"):
        validate_fixture(assembly, allowed, (base,), cap=3, max_pair_queries=0)
    assert validate_fixture(assembly, allowed, (base,), cap=3)["parts"] == 3
    assert bool(allowed.all())


def test_bucket_overlap_does_not_imply_positive_volume_overlap() -> None:
    # Bodies meet inside a coarse cell. The same bucket has two owners.
    left = Box((0, 0, 0), (10, 20, 8))
    right = Box((10, 0, 0), (30, 20, 8))
    assert set(left.buckets()) & set(right.buckets()) == {(0, 0, 0)}
    assert not left.overlaps(right)
    assert left.overlaps(Box((9, 0, 0), (29, 20, 8)))


def test_fixture_rejects_unevaluated_orientation_and_wrong_clearance() -> None:
    base = placement("3023", Pose((0, 0, 0)))
    allowed = np.ones((3, 3, 3), bool)
    tilted = placement("3024", Pose((0, 0, 8), ((0, 0, 1), (0, 1, 0), (-1, 0, 0))))
    with pytest.raises(ValueError, match="Unevaluated"):
        validate_fixture((base, tilted), allowed, (base,), cap=3)

    stud = Connector((20, 10, 8), (0, 0, 1), True)
    assert not stud.mates(Connector((21, 10, 8), (0, 0, -1), False))
    assert not stud.mates(Connector((20, 10, 8), (0, 0, 1), False))
    invalid = Connector((20, 10, 8), (0, 0, 2), True)
    assert not invalid.mates(Connector((20, 10, 8), (0, 0, -2), False))


def test_asymmetric_curved_slope_retains_authentic_visual_geometry() -> None:
    part = eligible_parts(expanded=True)["11477"]
    legacy = adapt_legacy(BrickPlacement(part, GridPosition(0, 0, 0), 0), "ldraw:0")
    root = Path(__file__).resolve().parents[2] / "part_geometry/ldraw_source"
    report = geometry_audit(root, (legacy,))
    assert report["11477"]["equivalentVertexLocations"] is True


def test_nominal_jumper_receiver_sections_include_both_end_receivers() -> None:
    root = Path(__file__).resolve().parents[2] / "part_geometry/ldraw_source"
    report = receiver_source_sections("15573", raw_triangles(root, "15573"))
    assert report["radiusByReceiverAndDepthLdu"] == [[6.0] * 4, [6.0] * 4]
    filled_body = box(extents=(40, 8, 20))
    with pytest.raises(ValueError, match="obstructed"):
        receiver_source_sections("15573", filled_body.triangles + (0, 4, 0))


def test_regional_offset_options_are_exact_aligned_and_rank_deterministically() -> None:
    first = _offset_options((3, 4, 6))
    assert len(set(first)) == len(first) == 4
    offsets = {option.offset[1].pose.translation for option in first}
    assert offsets == {(50, 80, 48), (70, 80, 48), (60, 70, 48), (60, 90, 48)}
    points = np.array([[28.0, 34.0, 22.4]])
    normals = np.array([[0.0, 0.0, 1.0]])
    ranked = sorted(first, key=lambda option: _rank(option, points, normals))
    regenerated = _offset_options((3, 4, 6))
    assert ranked == sorted(regenerated, key=lambda option: _rank(option, points, normals))


def test_regional_matching_plate_swap_retains_lower_links_and_checks_upper_dependents() -> None:
    plate = eligible_parts(expanded=True)["3023"]
    cap = eligible_parts(expanded=True)["3024"]
    base = BrickPlacement(plate, GridPosition(0, 0, 0), 0)
    upper = BrickPlacement(plate, GridPosition(0, 0, 1), 0)
    allowed = np.ones((2, 1, 4), bool)
    empty = np.zeros_like(allowed)
    index = AssemblyIndex.build((base, upper), allowed, expanded=True)
    masks = RepairMasks(allowed, empty, empty, empty, index.owners >= 0)
    proposed = _offset_options((0, 0, 2))[1]
    trial = _replace_matching_plate(proposed, index)
    assert trial.removed == {1}
    assert _offset_rejection(trial, index, masks, cap=3) is None
    assert index.placements == {0: base, 1: upper}

    dependent = BrickPlacement(cap, GridPosition(0, 0, 2), 0)
    obstructed = AssemblyIndex.build((base, upper, dependent), allowed, expanded=True)
    assert not _replace_matching_plate(proposed, obstructed).removed
