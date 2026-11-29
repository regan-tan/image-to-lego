"""Deterministic regressions for offline hollow material and mechanical contracts."""

from itertools import product
from typing import Any, cast

import numpy as np
import pytest

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM, CellClass, SourceGeometry, SourceVolume
from app.conversion.packing_v8 import pack_volume
from app.conversion.v8_outputs import model_export
from app.conversion.v83_mechanics import AssemblyIndex, components, eligible_parts, validate_final
from app.conversion.v85_foundation import (
    FoundationUnavailable,
    build_foundation,
    validate_foundation,
)
from app.conversion.v86_run import _coverage
from app.conversion.v86_shell import plan_shell


def volume_for(solid: np.ndarray) -> SourceVolume:
    classes = np.where(solid, CellClass.INTERIOR, CellClass.EXTERIOR)
    return SourceVolume(classes, solid, np.zeros_like(solid), 0, int(solid.sum()), solid.copy())


def test_physical_thickness_and_disjoint_material_masks() -> None:
    volume = volume_for(np.ones((13, 13, 36), dtype=bool))
    one_stud = plan_shell(volume, 8)
    assert one_stud.radii_cells == (1, 1, 3)
    assert one_stud.shell[0, 6, 18] and not one_stud.shell[1, 6, 18]
    assert one_stud.shell[6, 6, 2] and not one_stud.shell[6, 6, 3]
    thicker = plan_shell(volume, 8.01)
    assert thicker.radii_cells == (2, 2, 3)
    assert thicker.shell[1, 6, 18] and not thicker.shell[2, 6, 18]
    masks = (one_stud.shell, one_stud.reinforcement, one_stud.hollow)
    np.testing.assert_array_equal(np.sum(masks, axis=0), volume.target)
    assert one_stud.hollow.sum() > one_stud.reinforcement.sum() > 0
    assert not one_stud.unreachable_shell.any()
    with pytest.raises(ValueError, match="Shell thickness"):
        plan_shell(volume, float("nan"))


def test_curved_shell_retains_thin_feature_and_protected_bore() -> None:
    pitch = np.asarray(CELL_MM)[:, None, None, None]
    centre = np.asarray((9, 9, 22))[:, None, None, None]
    xyz = (np.indices((22, 19, 45)) - centre) * pitch
    solid = (xyz**2).sum(axis=0) < 64**2
    solid[16:22, 9, 22] = True
    solid[8:10, 8:10, :] = False
    volume = volume_for(solid)
    plan = plan_shell(volume, 8)
    assert plan.hollow.any()
    assert plan.shell[16:22, 9, 22].all()
    assert not (plan.shell | plan.reinforcement | plan.hollow)[8:10, 8:10].any()
    assert plan.shell[10, 9, 22]  # Wall alongside the protected opening.
    assert plan.unreachable_shell[21, 9, 22]


def test_inferred_cells_require_unanimous_evidence_and_observed_cells_stay() -> None:
    solid = np.ones((11, 11, 30), dtype=bool)
    volume = volume_for(solid)
    volume.classes[:] = CellClass.INFERRED
    assert volume.unanimous_interior is not None
    volume.unanimous_interior[4, 4, 12] = False
    volume.observed_surface[6, 6, 18] = True
    plan = plan_shell(volume, 8)
    assert plan.hollow.any()
    for x, y, z in product(range(3, 6), range(3, 6), range(9, 16)):
        assert plan.shell[x, y, z]
    assert plan.shell[6, 6, 18] and plan.shell[6, 6, 21]


def test_supported_overhang_and_disconnected_region() -> None:
    solid = np.zeros((6, 3, 6), dtype=bool)
    solid[1, 0, :3] = solid[1:3, 0, 3] = True
    solid[5, 2, 5] = True
    plan = plan_shell(volume_for(solid), 8)
    packed = pack_volume(plan.shell | plan.reinforcement, max_parts=20)
    index = AssemblyIndex.build(packed.placements, solid, expanded=True)
    mechanics, _ = validate_final(index, components(index.links), 20)
    assert mechanics.occupancy[2, 0, 3]  # Across a bonded plate from its grounded neighbour.
    assert mechanics.unsupported == mechanics.ungrounded == mechanics.protected_cells_filled == 0
    assert plan.unreachable_shell.sum() == 1 and plan.unreachable_shell[5, 2, 5]
    assert not mechanics.occupancy[5, 2, 5]


def test_hollow_coverage_foundation_and_deterministic_exports() -> None:
    volume = volume_for(np.ones((8, 6, 18), dtype=bool))
    plan = plan_shell(volume, 8)
    allowed = plan.shell | plan.reinforcement
    packed = pack_volume(allowed, max_parts=200)
    assert packed == pack_volume(allowed, max_parts=200)
    index = AssemblyIndex.build(packed.placements, allowed, expanded=True)
    foundation = build_foundation(index, 200)
    final, mechanical, checks = validate_foundation(index, foundation, 200)
    assert len(final) <= 200 and mechanical.passed and not mechanical.isolated
    assert checks["foundationComponents"] == 1 and checks["attachedGroundPlacements"]
    occupied = mechanical.occupancy[:8, :6, 2:]
    coverage = _coverage(volume, plan, occupied, None)["full"]
    assert coverage["shell"]["coverage"] > coverage["solid"]["coverage"]
    assert coverage["reinforcement"]["coverage"] > 0
    assert not np.any(occupied & plan.hollow)
    source = SourceGeometry(
        np.empty((0, 3)), np.empty((0, 3)), np.empty((0, 3)), core.GridSize(8, 6, 18), True, {}
    )
    model, bom, ldraw = model_export(
        source, "a" * 64, final, mechanical, 200, packed.operations, "incomplete", refined=True
    )
    placements = cast(list[dict[str, Any]], model["placements"])
    references = [line.split() for line in ldraw.splitlines() if line.startswith("1 ")]
    assert len(placements) == len(references) == len(final) == bom["totalParts"]
    for row, placement, part in zip(references, placements, final, strict=True):
        assert placement["partId"] == part.brick_type.part_id
        assert row[-1] == f"{part.brick_type.ldraw_id or placement['partId']}.dat"
    assert all(p["partColorVerified"] for p in placements)


def test_mixed_validation_and_part_and_work_limits() -> None:
    parts = eligible_parts(expanded=True)
    solid = np.ones((2, 1, 4), dtype=bool)
    plan = plan_shell(volume_for(solid), 8)
    placements = (
        core.BrickPlacement(parts["3023"], core.GridPosition(0, 0, 0), 0),
        core.BrickPlacement(parts["3040b"], core.GridPosition(0, 0, 1), 0),
    )
    index = AssemblyIndex.build(placements, plan.shell, expanded=True)
    checked, _ = validate_final(index, components(index.links), 2)
    assert checked.passed
    with pytest.raises(FoundationUnavailable, match="only 0 remain"):
        build_foundation(index, 2)
    capped = pack_volume(plan.shell, max_parts=1)
    assert len(capped.placements) == 1 and capped.stop_reason == "part cap"
    exhausted = pack_volume(plan.shell, max_parts=2, max_operations=1)
    assert exhausted.operations == 1 and exhausted.stop_reason == "operation limit"
