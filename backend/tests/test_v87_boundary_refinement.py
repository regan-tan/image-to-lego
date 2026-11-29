"""Focused regressions for the offline V8.7 strict boundary workflow."""

from collections import Counter
from time import monotonic
from typing import Any, cast

import numpy as np
import pytest
from trimesh.creation import box

from app.conversion import core
from app.conversion.geometry_first_v8 import ResourceExhausted, SourceGeometry
from app.conversion.v8_outputs import _ldraw_transform, model_export
from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, rasterize
from app.conversion.v83_mechanics import AssemblyIndex, components, validate_final
from app.conversion.v83_surface import View, assembly_bodies, face_normals
from app.conversion.v84_reconstruction import _triangles, pose_record
from app.conversion.v87_boundary import boundary_evidence
from app.conversion.v87_refinement import (
    RepairMasks,
    _placement,
    refine,
    specialized_options,
    supports_for,
)


@pytest.mark.parametrize("closed", [False, True])
def test_boundary_returns_unsigned_exact_local_samples(closed: bool) -> None:
    mesh = box(extents=(4, 4, 2))
    triangles = np.asarray(mesh.triangles) + (4, 4, 1.6)
    if not closed:
        triangles = np.array([[(0, 0, 0.6), (8, 0, 0.6), (0, 8, 0.6)]])
    queried = np.zeros((5, 5, 5), bool)
    queried[0, 0, 0] = queried[4, 4, 4] = True
    evidence = boundary_evidence(triangles, queried, watertight=closed, max_operations=10_000)
    assert evidence.topology_closed is closed
    first = np.flatnonzero((evidence.cells == (0, 0, 0)).all(axis=1))[0]
    assert evidence.intersecting_triangles[first] > 0
    assert evidence.distance_mm[first, 0] == pytest.approx(1)
    if not closed:
        np.testing.assert_allclose(evidence.closest_mm[first, 0], (4, 4, 0.6))
        np.testing.assert_allclose(evidence.normals[first, 0], (0, 0, 1))
        assert evidence.orientation_consistency[first] == pytest.approx(1)
    last = np.flatnonzero((evidence.cells == (4, 4, 4)).all(axis=1))[0]
    assert (evidence.face_ids[last] == -1).all()
    assert np.isnan(evidence.distance_mm[last]).all()
    with pytest.raises(ResourceExhausted, match="operation limit"):
        boundary_evidence(triangles, queried, watertight=closed, max_operations=1)


def _trial(
    initial: tuple[core.BrickPlacement, ...],
    target: tuple[core.BrickPlacement, ...],
    allowed: np.ndarray,
    masks: RepairMasks,
    seed: tuple[int, int, int],
    *,
    missing: bool,
    cap: int = 20,
    option_limit: int = 100,
) -> tuple[AssemblyIndex, dict[str, object]]:
    before, _ = assembly_bodies(initial)
    surface, _ = assembly_bodies(target)
    camera = camera_for(np.array(((0, 0, 0), (40, 24, 32))), VISUAL_VIEWS["top"], 94)
    view = View(camera, rasterize(surface, camera), rasterize(before, camera))
    index = AssemblyIndex.build(initial, allowed, expanded=True)
    report = refine(
        index,
        masks,
        iter([(seed, missing)]),
        ({"top": view},),
        lambda _: (np.empty((0, 3)), np.empty((0, 3))),
        cap,
        monotonic() + 10,
        lambda _: None,
        option_limit=option_limit,
    )
    return index, report


def test_exterior_support_recovers_overhang_without_filling_cavity() -> None:
    base = _placement("3005", (0, 0, 0))
    first_bridge = _placement("3023", (0, 0, 3))
    second_bridge = _placement("3023", (1, 0, 4))
    exterior = _placement("3024", (2, 0, 5))
    target = base, first_bridge, second_bridge, exterior
    shape = (5, 3, 8)
    allowed = np.zeros(shape, bool)
    allowed[0, 0, :4] = allowed[1, 0, 3:5] = allowed[2, 0, 4:6] = True
    allowed[4, 2, 6] = True  # Unrelated cavity.
    shell = np.zeros_like(allowed)
    shell[2, 0, 5] = True
    hollow = allowed.copy()
    hollow[0, 0, :3] = hollow[2, 0, 5] = False
    occupied = allowed & ~shell & ~hollow
    masks = RepairMasks(shell, occupied, hollow, shell, occupied)
    base_index = AssemblyIndex.build((base,), allowed, expanded=True)
    assert any(len(path) == 2 for path in supports_for(base_index, exterior))
    index, report = _trial((base,), target, allowed, masks, (2, 0, 5), missing=True)
    accepted = cast(list[dict[str, Any]], report["accepted"])
    assert accepted and accepted[0]["cavityCellsConsumed"] == 4
    assert accepted[0]["recoveredObservedCells"] == 1
    result, _ = validate_final(index, [{0}], 20)
    assert result.passed
    assert result.occupancy[2, 0, 5]
    assert not result.occupancy[4, 2, 6]


def test_unsupported_or_protected_replacements_leave_index_unchanged() -> None:
    base = _placement("3005", (0, 0, 0))
    bridge = _placement("3023", (0, 0, 3))
    allowed = np.ones((4, 3, 9), bool)
    allowed[1, 0, 3] = False
    index = AssemblyIndex.build((base,), allowed, expanded=True)
    before = index.owners.copy()
    assert index.replace(set(), (bridge,), 20) == "protected space"
    assert index.replace(set(), (_placement("3024", (2, 0, 3)),), 20) == "lost direct support"
    assert index.replace(set(), (_placement("3024", (0, 0, 3)),), 1) == "part cap"
    np.testing.assert_array_equal(index.owners, before)
    assert tuple(index.placements.values()) == (base,)


def test_adaptive_plates_need_a_better_contour_and_respect_part_cap() -> None:
    base = _placement("3023", (0, 0, 0))
    brick = _placement("3005", (0, 0, 1))
    target = base, _placement("3024", (0, 0, 1)), _placement("3024", (0, 0, 2))
    allowed = np.ones((5, 3, 8), bool)
    empty = np.zeros_like(allowed)
    initial = base, brick
    masks = RepairMasks(allowed, empty, empty, empty, allowed)
    index, report = _trial(initial, target, allowed, masks, (0, 0, 3), missing=False)
    assert [pose_record(p) for p in index.placements.values()] == [pose_record(p) for p in target]
    assert cast(list[dict[str, Any]], report["accepted"])[0]["method"] == "adaptive plates"
    for variant, cap in ((initial, 20), (target, 2)):
        unchanged, report = _trial(
            initial, variant, allowed, masks, (0, 0, 3), missing=False, cap=cap
        )
        assert tuple(unchanged.placements.values()) == initial
        assert report["accepted"] == []


def test_specialized_hull_normals_rank_real_slope_and_validate_collision() -> None:
    slope = _placement("3040b", (1, 1, 3), 90)
    triangles = _triangles(slope)
    normals = face_normals(triangles)
    slanted = (normals[:, 2] > 0.1) & (normals[:, 2] < 0.99)
    fits = specialized_options((1, 1, 5), False, triangles[slanted].mean(axis=1), normals[slanted])
    assert fits[0][1] == slope
    with pytest.raises(ValueError, match="Collision"):
        AssemblyIndex.build(
            (slope, _placement("3024", (1, 1, 3))),
            np.ones((5, 4, 10), bool),
            expanded=True,
        )


def test_limited_refinement_keeps_best_accepted_patch_and_exports_every_pose() -> None:
    base = _placement("3023", (0, 0, 0))
    brick = _placement("3005", (0, 0, 1))
    initial = base, brick
    target = base, _placement("3024", (0, 0, 1)), _placement("3024", (0, 0, 2))
    allowed = np.ones((5, 3, 8), bool)
    empty = np.zeros_like(allowed)
    masks = RepairMasks(allowed, empty, empty, empty, allowed)
    index, report = _trial(
        initial, target, allowed, masks, (0, 0, 3), missing=False, option_limit=1
    )
    assert report["stopReason"] == "option limit"
    parts = tuple(index.placements.values())
    assert [pose_record(p) for p in parts] == [pose_record(p) for p in target]
    rebuilt = AssemblyIndex.build(parts, allowed, expanded=True)
    checked, _ = validate_final(rebuilt, components(rebuilt.links), 3)
    assert checked.passed and checked.connection_edges == 2
    source = SourceGeometry(
        np.empty((0, 3)),
        np.empty((0, 3), int),
        np.empty((0, 3), int),
        core.GridSize(*allowed.shape),
        False,
        {},
    )
    model, inventory, ldraw = model_export(
        source, "test", parts, checked, 3, 1, "incomplete", refined=True
    )
    poses = cast(list[dict[str, Any]], model["placements"])
    counts = cast(list[dict[str, Any]], inventory["parts"])
    lines = ldraw.splitlines()[2:]
    assert model["partCount"] == inventory["totalParts"] == len(poses) == len(lines) == 3
    assert Counter((p["partId"], p["colorId"]) for p in poses) == {
        (p["partId"], p["colorId"]): p["quantity"] for p in counts
    }
    assert [line.rsplit(" ", 1)[0].split(" ", 2)[2] for line in lines] == [
        _ldraw_transform(part) for part in parts
    ]
