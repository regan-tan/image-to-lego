"""Offline surface-first geometry and whole-transaction regressions."""

from pathlib import Path
from types import SimpleNamespace
from typing import cast

import numpy as np
import pytest

from app.conversion.geometry_first_v8 import ResourceExhausted
from app.conversion.v8_visuals import Camera, rasterize
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import View
from app.conversion.v85_foundation import Foundation, validate_foundation
from app.conversion.v87_refinement import RepairMasks, _placement
from app.conversion.v88_regional import Option, _offset_options
from app.conversion.v89_experiment import Study
from app.conversion.v810_reconstruction import (
    Exterior,
    anchor_plans,
    constraints,
    diagnostic_stock,
    exterior_options,
    exterior_triangles,
    regional_plans,
)
from app.conversion.v810_surface import FEATURES, SurfaceWindow, freeze_regions, region_camera
from scripts.run_geometry_first_v88 import _json
from scripts.run_geometry_first_v810 import preserve_checkpoint

ROOT = Path(__file__).resolve().parents[2] / "part_geometry" / "ldraw_source"
NEIGHBORHOOD = np.array([[0, 0, 1], [5, 5, 7]])


def stock(*, cap: int = 20) -> Study:
    parts = (
        _placement("3023", (1, 1, 0)),
        _placement("3024", (1, 1, 1)),
        _placement("3024", (2, 1, 1)),
    )
    allowed = np.ones((5, 5, 8), dtype=bool)
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    empty = np.zeros_like(allowed)
    return cast(
        Study,
        SimpleNamespace(
            index=index,
            subject_cap=cap,
            protected=empty.copy(),
            masks=RepairMasks(empty, empty, empty.copy(), empty, index.owners >= 0),
        ),
    )


def test_exact_anchor_reconstruction_with_retained_interfaces_and_rollback() -> None:
    study = stock()
    offset = _offset_options((2, 1, 3))[0].offset
    cap = Exterior("G2", geometry_only=(offset[-1],), offset_assembly=offset)
    plans = list(anchor_plans(study, cap, NEIGHBORHOOD))
    assert plans == list(anchor_plans(study, cap, NEIGHBORHOOD))
    intended = next(plan for plan, _ in plans if plan.removed == {1, 2})
    before = study.index.owners.copy()
    check = constraints(study, intended)
    assert check["strictlyFeasible"]
    assert len(check["requiredRetainedInterfaces"]) == 2
    assert len(check["mixedNominalEvidence"]["engagements"]) == 3
    assert cap.geometry_only[0].pose.translation == (30, 20, 24)
    assert study.index.links == {0: {1, 2}, 1: {0}, 2: {0}}
    np.testing.assert_array_equal(study.index.owners, before)


def test_strict_masks_cap_and_foundation_survive_failed_transaction() -> None:
    study = stock(cap=3)
    study.protected[1, 1, 2] = True
    study.masks.hollow[1, 1, 2] = True
    exterior = Exterior("G1", (_placement("3024", (1, 1, 2)),))
    mesh = exterior_triangles(ROOT, exterior)
    mask_snapshot = study.protected.copy()
    index_snapshot = study.index.owners.copy()
    _, hypothetical = diagnostic_stock(study, exterior, mesh)
    assert hypothetical["intrinsicBodyClearance"]
    assert hypothetical["historicalIntersectionExactNominalMm3"] == pytest.approx(204.8)
    candidate = next(option for option, _ in regional_plans(study, exterior, NEIGHBORHOOD))
    review = constraints(study, candidate)
    assert not review["strictlyFeasible"]
    assert review["newCavityCells"] == 1
    assert "historical material permission" in review["independentFailures"]
    assert "hollow and part budget" in review["independentFailures"]
    np.testing.assert_array_equal(study.index.owners, index_snapshot)
    np.testing.assert_array_equal(study.protected, mask_snapshot)
    assert study.index.placements[0] == _placement("3023", (1, 1, 0))


def test_coherent_upright_transaction_preserves_grounding() -> None:
    study = stock()
    exterior = Exterior("G1", (_placement("3023", (1, 1, 1)), _placement("3023", (1, 1, 2))))
    candidate = next(option for option, _ in regional_plans(study, exterior, NEIGHBORHOOD))
    assert candidate.removed == {1, 2}
    assert constraints(study, candidate)["strictlyFeasible"]
    assert study.index.replace(set(candidate.removed), candidate.upright, study.subject_cap) is None
    foundation_parts = (_placement("3023", (1, 1, 0)), _placement("3023", (1, 1, 1)))
    mask = np.zeros((5, 5, 2), dtype=bool)
    mask[1:3, 1, :] = True
    _, result, summary = validate_foundation(
        study.index, Foundation(foundation_parts, mask, {}, 0), 20
    )
    assert result.components == 1 and result.unsupported == 0
    assert summary["interfaceEdges"] == 1


def test_authored_sideways_geometry_is_not_locally_admitted() -> None:
    study = stock()
    sideways = next(
        p for p in exterior_options((2, 2, 3), "G3") if p.geometry_only[0].part_id == "11477"
    )
    physical = sideways.physical()[0]
    assert len(exterior_triangles(ROOT, sideways)) > 0
    assert physical.type_one().endswith("11477.dat")
    review = constraints(study, Option("unverified", frozenset(), (), sideways.physical()))
    assert not review["strictlyFeasible"]
    assert "verified metadata" in review["independentFailures"]


def test_continuous_objective_measures_known_shift_and_bounds_resource_use() -> None:
    camera = Camera(np.zeros(3), np.eye(3), 1, 25, None, None)
    surface = np.asarray([[[-10, -10, 0], [10, -10, 0], [0, 10, 0]]], dtype=float)
    fixed = SurfaceWindow.build(camera, surface)
    correct, _ = fixed.measure(surface)
    displaced, _ = fixed.measure(surface + (0, 0, 3))
    assert correct["scoreMm"] == pytest.approx(0)
    assert displaced["sourceToPartMm"] == pytest.approx(3)
    assert displaced["partToSourceMm"] == pytest.approx(3)
    assert displaced["frozenCameraDepthLossMmRays"] == pytest.approx(3 * fixed.source.visible.sum())
    assert displaced["normalDiscrepancyDegrees"] == 0
    with pytest.raises(ResourceExhausted):
        fixed.measure(np.repeat(surface, 24_001, axis=0))


def test_freeze_keeps_archived_sets_separate_and_reuses_frozen_center_ray() -> None:
    camera = Camera(np.array([96.0, 96.0, 12.0]), np.eye(3), 1, 180, None, None)
    surface = np.asarray(
        [
            [[0.0, 0.0, 12.0], [192.0, 0.0, 12.0], [192.0, 192.0, 12.0]],
            [[0.0, 0.0, 12.0], [192.0, 192.0, 12.0], [0.0, 192.0, 12.0]],
        ]
    )
    frame = rasterize(surface, camera)
    reference = View(camera, frame, frame)
    normals = np.asarray([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]])
    study = cast(
        Study,
        SimpleNamespace(
            index=SimpleNamespace(allowed=np.ones((24, 24, 20), dtype=bool)),
            head=SimpleNamespace(
                views={"top": reference}, source_normals=normals, body_normals=normals
            ),
        ),
    )
    historical, holdout = [[(6, 6, 3), True]], [[(16, 16, 3), False]]
    regions = freeze_regions(study, historical, holdout)
    assert regions == freeze_regions(study, historical, holdout)
    assert [r.cell for r in regions if r.cohort == "holdout"] == [(16, 16, 3)]
    assert {r.criterion for r in regions if r.cohort == "geometry"} == set(FEATURES)
    chosen = regions[-1]
    sampled = region_camera(chosen, reference, np.array([[0, 0, 0], [192, 192, 20]]))
    y, x = chosen.pixel
    offset = np.array([x - 89.5, 89.5 - y, 0])
    np.testing.assert_array_equal(sampled.center, camera.center + offset)


def test_bad_or_slower_trial_does_not_replace_validated_checkpoint(tmp_path: Path) -> None:
    checkpoint = tmp_path / "checkpoint.json"
    best = {"sourceSha256": "source", "summary": {"head": {"normalizedDepthPercent": 0.75}}}
    preserve_checkpoint(checkpoint, best)
    preserve_checkpoint(
        checkpoint,
        {
            **best,
            "summary": {"head": {"normalizedDepthPercent": 0.76}},
        },
    )
    with pytest.raises(ValueError, match="source"):
        preserve_checkpoint(checkpoint, {**best, "sourceSha256": "different"})
    assert _json(checkpoint) == best
