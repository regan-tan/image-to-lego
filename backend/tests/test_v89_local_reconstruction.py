"""Deterministic permission, bounded search and mixed-clearance regressions."""

from pathlib import Path

import numpy as np
import pytest
from trimesh.creation import box

from app.conversion.geometry_first_v8 import ResourceExhausted
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v87_refinement import _placement
from app.conversion.v88_fixture import Box
from app.conversion.v88_regional import _offset_body, _offset_options
from app.conversion.v89_boundary import (
    MAX_TOTAL_EXTERIOR_MM3,
    certify,
    intrusion_boxes,
    permission,
)
from app.conversion.v89_fixtures import local_fixtures, permission_fixtures
from app.conversion.v89_local import joint_options, mixed_evidence
from app.conversion.v89_measurements import measure_physical
from scripts.v89_principal import _authentic_visual, _passes


def test_controlled_permission_calibration() -> None:
    report = permission_fixtures()
    assert report["passed"]
    assert report["falsePermissions"] == report["incorrectRejections"] == 0
    assert report["uncertainClassificationRate"] > 0.5
    assert report["analyticIntrusionIntervalsValid"]


def test_permitted_intrusion_is_candidate_specific_and_preserves_masks() -> None:
    mesh = box(extents=(32, 24, 9.55))
    mesh.apply_translation((16, 12, 4.775))
    boundary, _ = certify(mesh)
    assert boundary is not None
    allowed = np.ones((4, 4, 6), dtype=bool)
    allowed[1, 1, 2] = False
    saved = allowed.copy()
    hollow = np.zeros_like(allowed)
    openings = np.zeros_like(allowed)
    part = Box((10, 20, 16), (30, 40, 24))
    assert permission(part, allowed, boundary, openings=openings, hollow=hollow).accepted
    assert (
        permission(
            part,
            allowed,
            boundary,
            openings=openings,
            hollow=hollow,
            spent_mm3=MAX_TOTAL_EXTERIOR_MM3 - 1,
        ).reason
        == "exterior volume limit"
    )
    assert (
        permission(part, allowed, None, openings=openings, hollow=hollow).reason
        == "unknown boundary"
    )
    with pytest.raises(ResourceExhausted):
        permission(part, allowed, boundary, openings=openings, hollow=hollow, max_boxes=1)
    hollow[1, 1, 2] = True
    assert (
        permission(part, allowed, boundary, openings=openings, hollow=hollow).reason
        == "intentional hollow"
    )
    np.testing.assert_array_equal(allowed, saved)
    assert intrusion_boxes(part, allowed) == {(1, 1, 2): Box((20, 20, 16), (30, 40, 24))}


def test_mixed_anchor_and_collision_are_independent() -> None:
    report = local_fixtures()
    assert report["passed"]
    assert len(report["verifiedMixedPair"]["engagements"]) == 3
    assert report["rectangularCollision"]["body_collisions"]
    assert report["rectangularCollision"]["uncertain_clearance"]
    assert len(report["missingAnchors"]["unsupported_receivers"]) == 2
    assert len(report["jointReplacement"]["removed"]) == 2


def test_joint_half_stud_retiles_two_anchors_and_keeps_external_engagements() -> None:
    allowed = np.ones((5, 5, 8), dtype=bool)
    ground = _placement("3023", (1, 1, 0))
    left = _placement("3024", (1, 1, 1))
    right = _placement("3024", (2, 1, 1))
    index = AssemblyIndex.build((ground, left, right), allowed, expanded=True)
    cell = (2, 1, 3)
    shift = _offset_options(cell)[0]
    points = np.empty((0, 3))
    snapshot = index.owners.copy()
    options = tuple(joint_options(index, cell, True, points, points, (shift,)))
    assert options == tuple(joint_options(index, cell, True, points, points, (shift,)))
    legal = next(option for option in options if option.offset and option.removed == {1, 2})
    assert index.replace(set(legal.removed), legal.upright, 10, commit=False) is None
    assert index.replace(set(legal.removed), legal.upright, 1, commit=False) == "part cap"
    assert mixed_evidence(index, legal).passed
    with pytest.raises(ResourceExhausted):
        mixed_evidence(index, legal, max_queries=0)
    np.testing.assert_array_equal(index.owners, snapshot)
    assert len(index.placements) == 3
    assert index.links == {0: {1, 2}, 1: {0}, 2: {0}}
    assert _offset_body(legal.offset[1]).low[0] - _offset_body(legal.offset[0]).low[0] == 10


def test_saved_replay_reasons_are_not_short_circuited() -> None:
    import json

    path = (
        Path(__file__).resolve().parents[2]
        / "artifacts"
        / "v8"
        / "human-bust-64-v89"
        / "v88-candidate-rejection-matrix.json"
    )
    if not path.is_file():
        pytest.skip("The optional offline bust artifact is absent.")
    replay = json.loads(path.read_text(encoding="utf-8"))
    assert len(replay) == 48
    assert sum(r["firstV88Rejection"] == "protected space" for r in replay) == 40
    assert all(r["protectedClips"] for r in replay)
    assert any(
        r["firstV88Rejection"] == "protected space" and r["mixedEvidence"]["body_collisions"]
        for r in replay
    )


def test_specialized_body_has_partial_cells() -> None:
    solid = _placement("3024", (0, 0, 0))
    curve = _placement("15068", (0, 0, 1))
    result = measure_physical((solid, curve), (4, 4, 5))
    assert result["partiallyCoveredCells"] > 0
    assert result["positiveVolumeCellIntersection"] > result["fullyCoveredCells"]
    assert (
        result["nominalBodyVolumeMm3"]
        > measure_physical((solid,), (4, 4, 5))["nominalBodyVolumeMm3"]
    )


def test_authored_glb_geometry_and_colour_round_trip(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2] / "part_geometry" / "ldraw_source"
    output = tmp_path / "actual.glb"
    stock = (_placement("3024", (0, 0, 0)), _placement("3023", (0, 0, 1)))
    visual, report = _authentic_visual(stock, root, output, colour_ids=["ldraw:71", "ldraw:71"])
    assert output.is_file() and report["glbGeometryAndPaletteRoundTripVerified"]
    assert report["parts"] == 2
    assert len(visual.triangles) == report["authenticTriangles"]


def test_principal_acceptance_requires_head_gain_without_full_regression() -> None:
    row = {"normalizedDepthPercent": 1.0, "frozenDepthLossMmRays": 100, "missingRays": 3}
    original = {"full": row, "head": row}
    improvement = {"full": row, "head": {**row, "normalizedDepthPercent": 0.99}}
    assert _passes(original, improvement)
    assert not _passes(original, original)
    assert not _passes(original, {**improvement, "full": {**row, "missingRays": 4}})
