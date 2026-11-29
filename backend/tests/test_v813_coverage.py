"""Regressions for V8.13 offline coverage and stock transactions."""

import numpy as np

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v89_measurements import physical_cell_masks
from app.conversion.v813_coverage import (
    Proposal,
    center_occupancy,
    consolidate,
    missing_classes,
    preserves_engagements,
    recover,
    stock_shapes,
)
from scripts.run_geometry_first_v813 import checkpoint_rank, historical_requirements


def shape(part_id: str):
    return next(stock for stock in stock_shapes() if stock.part.part_id == part_id)


def test_demand_classes_are_exclusive_but_historical_gate_uses_original_masks() -> None:
    shell = np.array([True, False, False, False, False]).reshape(5, 1, 1)
    reinforcement = np.roll(shell, 1, axis=0)
    historical = shell | reinforcement | np.roll(shell, 2, axis=0)
    allowed = historical | np.roll(shell, 3, axis=0) | np.roll(shell, 4, axis=0)
    occupied = np.roll(shell, 4, axis=0)
    classes = missing_classes(shell, reinforcement, historical, allowed, occupied)
    assert classes.ravel().tolist() == [1, 2, 3, 4, 0]
    full = {"shell": {"cells": 137, "missing": 12}, "reinforcement": {"cells": 390, "missing": 41}}
    current = {"full": full, "head": full}
    reference_scope = {"shell": {"coverage": 0.975}, "reinforcement": {"coverage": 0.968}}
    reference = {"full": reference_scope, "head": reference_scope}
    result = historical_requirements(current, reference)
    assert result["full"]["shell"]["requiredOccupiedCells"] == 133
    assert result["full"]["shell"]["additionalCellsNeeded"] == 8
    assert result["head"]["reinforcement"]["additionalCellsNeeded"] == 25


def test_partial_body_preserves_the_historical_centre_definition() -> None:
    from app.conversion.core import BrickPlacement, GridPosition
    from app.conversion.v83_mechanics import eligible_parts
    from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
    from app.conversion.v83_surface import apply_colour

    slope = apply_colour(
        BrickPlacement(eligible_parts(expanded=True)["4286"], GridPosition(0, 0, 0), 0),
        REFINEMENT_COLORS_BY_KEY[DEFAULT_COLOR],
    )
    center, positive, full, volume = physical_cell_masks((slope,), (3, 1, 3))
    assert positive.sum() > full.sum()
    assert np.any(positive & ~center)
    assert full.sum() < volume < positive.sum()
    index = AssemblyIndex.build((slope,), np.ones((3, 1, 3), dtype=bool), expanded=True)
    assert np.array_equal(center_occupancy(index), center)


def test_consolidates_stacked_stock_without_changing_support_or_ground() -> None:
    plate = shape("3024")
    ground = plate.place((0, 0, 0), DEFAULT_COLOR)
    stacked = tuple(plate.place((0, 0, z), DEFAULT_COLOR) for z in range(1, 4))
    roof = plate.place((0, 0, 4), DEFAULT_COLOR)
    index = AssemblyIndex.build(
        (ground, *stacked, roof), np.ones((1, 1, 5), dtype=bool), expanded=True
    )
    before = center_occupancy(index)
    report = consolidate(index, 5, 100)
    assert report["equivalentGeometryAndColourSavings"] == 2
    assert tuple(index.placements.values())[:2] == (ground, roof)
    assert np.array_equal(before, center_occupancy(index))
    added_id = next(i for i in index.links if i not in {0, 4})
    assert index.links[added_id] == {0, 4}


def test_consolidation_rejects_stock_that_removes_an_external_engagement() -> None:
    plate = shape("3024")
    overhang = shape("3023")
    parts = (
        plate.place((0, 0, 0), DEFAULT_COLOR),
        *(plate.place((0, 0, z), DEFAULT_COLOR) for z in range(1, 4)),
        overhang.place((0, 0, 2), DEFAULT_COLOR),
    )
    # The candidate covers the first column, but cuts through an externally
    # engaged part extending beyond it at the middle plane.
    index = AssemblyIndex.build(
        (parts[0], parts[1], parts[4], parts[3]), np.ones((2, 1, 4), dtype=bool), expanded=True
    )
    replacement = shape("3005").place((0, 0, 1), DEFAULT_COLOR)
    assert not preserves_engagements(index, {1}, replacement)
    before = index.owners.copy()
    report = consolidate(index, 5, 100)
    assert report["equivalentGeometryAndColourSavings"] == 0
    assert report["rejectedByReason"]["cuts existing part"] > 0
    assert np.array_equal(index.owners, before)


def test_coverage_queue_builds_a_shared_bridge_and_upper_shell_transaction() -> None:
    allowed = np.zeros((3, 1, 3), dtype=bool)
    allowed[0, 0, 0] = True
    allowed[:2, 0, 1] = True
    allowed[1, 0, 2] = True
    foundation_receiver = shape("3024").place((0, 0, 0), DEFAULT_COLOR)
    index = AssemblyIndex.build((foundation_receiver,), allowed, expanded=True)
    classes = np.zeros(allowed.shape, dtype=np.uint8)
    classes[:2, 0, 1] = 2
    classes[1, 0, 2] = 1
    report, maps = recover(index, classes, classes == 1, classes, 3, 100)
    assert not maps["directlyAttachable"][1, 0, 2]
    assert maps["optimisticallyReachable"][1, 0, 2]
    assert len(report["accepted"]) == 1
    assert len(report["accepted"][0]) == 2
    assert np.array_equal(center_occupancy(index), allowed)
    assert index.placements[0] == foundation_receiver
    assert not center_occupancy(index)[2].any()


def test_part_cap_and_protected_replacement_leave_owners_and_links_unchanged() -> None:
    allowed = np.zeros((2, 1, 2), dtype=bool)
    allowed[0] = True
    first = shape("3024").place((0, 0, 0), DEFAULT_COLOR)
    index = AssemblyIndex.build((first,), allowed, expanded=True)
    forbidden = shape("3023").place((0, 0, 1), DEFAULT_COLOR)
    assert index.replace(set(), (forbidden,), 2) == "protected space"
    assert index.replace(set(), (forbidden,), 1) == "part cap"
    classes = np.where(allowed & ~center_occupancy(index), 2, 0)
    report, _ = recover(index, classes, classes == 1, classes, 1, 100)
    assert report["unspentParts"] == 0
    assert not report["accepted"]
    assert index.placements == {0: first}
    assert index.links == {0: set()}


def test_reinforcement_and_visible_coverage_precede_lower_cost_or_historical_backing() -> None:
    plate = shape("3024")
    supporting = Proposal(plate, (0, 0, 5), 4, 1, 0, 2)
    visible = Proposal(plate, (0, 0, 7), 3, 1, 1, 1)
    backing = Proposal(plate, (0, 0, 1), 1, 10, 0, 0)
    assert supporting.priority < visible.priority < backing.priority


def test_failed_fidelity_cannot_displace_a_verified_checkpoint_on_coverage_alone() -> None:
    material = {"adaptive": {"full": {"shell": {"missing": 4}, "reinforcement": {"missing": 1}}}}
    metrics = {"head": {"normalizedDepthPercent": 0.6}, "full": {"normalizedDepthPercent": 1.0}}
    original = {
        "material": material,
        "historicalRequirements": {},
        "fidelity": {"summary": metrics},
        "result": {"gatesFailed": ["adaptive coverage"], "parts": 9},
    }
    worse = {**original, "result": {"gatesFailed": ["full silhouette"], "parts": 8}}
    assert checkpoint_rank(original) < checkpoint_rank(worse)


def test_additive_consolidation_uses_only_permitted_backing() -> None:
    plate = shape("3024")
    ground = shape("3023").place((0, 0, 0), DEFAULT_COLOR)
    parts = (ground, *(plate.place((0, 0, z), DEFAULT_COLOR) for z in range(1, 4)))
    allowed = np.ones((2, 1, 4), dtype=bool)
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    backing = np.zeros_like(allowed)
    backing[1, 0, 1:] = True
    report = consolidate(index, 4, 100, backing=backing)
    assert report["equivalentGeometryAndColourSavings"] == 0
    assert report["additiveBackingSavings"] == 2
    assert report["addedBackingCells"] == 3
    assert np.array_equal(center_occupancy(index), allowed)
    assert index.placements[0] == ground


def test_canonical_inventory_and_ldraw_audit_rejects_a_changed_pose(tmp_path) -> None:
    import pytest

    from app.conversion.core import GridSize
    from app.conversion.geometry_first_v8 import SourceGeometry
    from app.conversion.packing_v8 import validate_assembly
    from app.conversion.v8_outputs import model_export
    from app.conversion.v88_pose import adapt_legacy
    from scripts.run_geometry_first_v88 import _canonical, _write
    from scripts.run_geometry_first_v813 import audit_rows

    parts = (
        shape("3023").place((0, 0, 0), DEFAULT_COLOR),
        shape("3024").place((1, 0, 1), DEFAULT_COLOR),
    )
    empty = np.empty((0, 3))
    source = SourceGeometry(empty, empty, empty, GridSize(2, 1, 2), True, {})
    mechanics = validate_assembly(parts, np.ones((2, 1, 2), dtype=bool), 2)
    canonical, inventory, ldraw = model_export(
        source, "fixture", parts, mechanics, 2, 1, "incomplete diagnostic", refined=True
    )
    poses = tuple(
        adapt_legacy(part, row["colorId"])
        for part, row in zip(parts, canonical["placements"], strict=True)
    )
    _write(tmp_path / "canonical-lego-model.json", canonical)
    _write(tmp_path / "parts-list.json", inventory)
    _write(tmp_path / "canonical-physical-poses.json", _canonical(poses, True))
    path = tmp_path / "model.ldr"
    path.write_text(ldraw, encoding="utf-8")
    audit_rows(tmp_path, parts)
    path.write_text(ldraw.replace(poses[-1].type_one(), ""), encoding="utf-8")
    with pytest.raises(ValueError, match="LDraw pose mismatch"):
        audit_rows(tmp_path, parts)


def test_manifest_keeps_independent_run_directories_out_of_checkpoint(tmp_path) -> None:
    from scripts.run_geometry_first_v88 import _json
    from scripts.run_geometry_first_v813 import write_manifest

    (tmp_path / "arm-a").mkdir()
    (tmp_path / "other-run").mkdir()
    (tmp_path / "arm-a" / "result.json").write_text("{}", encoding="utf-8")
    (tmp_path / "other-run" / "run-state.json").write_text("{}", encoding="utf-8")
    write_manifest(tmp_path)
    assert set(_json(tmp_path / "artifact-manifest.json")) == {"arm-a/result.json"}
