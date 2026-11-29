"""Geometry and mechanics regressions for bounded offline V8.4 reconstruction."""

import json
from time import monotonic

import numpy as np
import pytest
import trimesh

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry
from app.conversion.v8_outputs import model_export
from app.conversion.v83_mechanics import (
    AssemblyIndex,
    body_overlap,
    components,
    eligible_parts,
    inside_protection,
    validate_final,
)
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import apply_colour, assembly_bodies, capture, depth_measurement
from app.conversion.v84_parts import extra_body_triangles, v84_supports
from app.conversion.v84_reconstruction import patch_gain, reconstruct
from app.conversion.v84_run import restore_patches


def part(key: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> core.BrickPlacement:
    return core.BrickPlacement(
        eligible_parts(expanded=True)[key], core.GridPosition(x, y, z), angle
    )


def reference(
    pieces: tuple[core.BrickPlacement, ...],
    allowed: np.ndarray,
) -> tuple[SourceGeometry, np.ndarray]:
    triangles, _ = assembly_bodies(pieces)
    faces = np.arange(triangles.size // 3).reshape(-1, 3)
    return (
        SourceGeometry(
            triangles.reshape(-1, 3), faces, faces, core.GridSize(*allowed.shape), True, {}, None
        ),
        np.asarray(((0, 0, 0), np.asarray(allowed.shape) * CELL_MM)),
    )


@pytest.mark.parametrize("key", ["11477", "15068", "3040b"])
def test_reviewed_profile_asset_colour_and_export(key: str) -> None:
    cap = part(key, z=1)
    mesh = trimesh.Trimesh(
        vertices=extra_body_triangles(key).reshape(-1, 3),
        faces=np.arange(extra_body_triangles(key).size // 3).reshape(-1, 3),
    )
    assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0
    assert len(np.unique(mesh.face_normals[:, 2].round(3))) >= (3 if key == "3040b" else 6)
    allowed = np.ones((2, 2, 4), dtype=bool)
    base = part("3024")
    supported = (base, cap)
    index = AssemblyIndex.build(supported, allowed, expanded=True)
    checked, details = validate_final(index, components(index.links), 2)
    assert (
        checked.passed and checked.connection_edges == 1 and details["originalPartitionPreserved"]
    )
    source, _ = reference(supported, allowed)
    model, bom, ldraw = model_export(
        source, "a" * 64, supported, checked, 2, 1, "completed", refined=True, reconstruction=True
    )
    assert model["metadata"]["algorithmVersion"] == "geometry-first-v8.4"
    assert model["placements"][1]["geometryAsset"] == key
    assert any(p["partId"] == key and p["colorId"] == "ldraw:71" for p in bom["parts"])
    # 3040b locates its origin one brick above the buried base; both bows have
    # their source origin on the base plane. Verify the labels and translations.
    z_ldu = -32 if key == "3040b" else -8
    assert int(ldraw.splitlines()[-1].split()[3]) == z_ldu
    assert ldraw.splitlines()[-1].endswith(f" {key}.dat")
    unverified = apply_colour(cap, REFINEMENT_COLORS_BY_KEY["sand_red"])
    assert index.replace({1}, (unverified,), 2) == "unverified part colour"


@pytest.mark.parametrize("rotation,low", [(0, (0, 0)), (90, (0, 1)), (180, (1, 0)), (270, (0, 0))])
def test_curved_overhang_protection_and_connector_rotation(
    rotation: int,
    low: tuple[int, int],
) -> None:
    slope = part("11477", z=1, angle=rotation)
    assert v84_supports(part("3024", *low), slope)
    high = (1 - low[0], low[1]) if rotation % 180 == 0 else (low[0], 1 - low[1])
    assert not v84_supports(part("3024", *high), slope)
    assert not v84_supports(slope, part("3024", *low, z=3))
    assert not body_overlap(slope, part("3024", *high, z=1))
    assert body_overlap(slope, part("3024", *high, z=2))
    assert body_overlap(part("3024", *low, z=1), slope)
    allowed = np.ones((2, 2, 3), dtype=bool)
    allowed[*high, 1] = False
    assert inside_protection(slope, allowed)
    allowed[*high, 2] = False
    assert not inside_protection(slope, allowed)
    index = AssemblyIndex.build((part("3024", *low),), allowed, expanded=True)
    assert (
        index.replace(set(), (part("11477", z=1, angle=45),), 2) == "ineligible part configuration"
    )


@pytest.mark.parametrize("key,z", [("11477", 4), ("3040b", 5)])
def test_multi_part_retile_improves_continuous_fixture_and_preserves_external_attachment(
    key: str,
    z: int,
) -> None:
    allowed = np.ones((3, 1, 7), dtype=bool)
    foundation = part("3622")
    original = (foundation, part("3005", z=3), part("3004", x=1, z=3), part("3024", x=2, z=6))
    expected = (foundation, part(key, z=3), part("3005", x=2, z=3), original[-1])
    source, bounds = reference(expected, allowed)
    baseline = capture(source, original, bounds)
    index = AssemblyIndex.build(original, allowed, expanded=True)
    groups = components(index.links)
    report = reconstruct(
        index, iter([((0, 0, z), False)]), (baseline.views,), 6, 64, monotonic() + 30
    )
    assert len(report.accepted) == 1
    assert report.accepted[0]["removedIds"] == [1, 2]
    assert set(index.placements.values()) == set(expected)
    checked, details = validate_final(index, groups, 6)
    assert checked.passed and details["originalPartitionPreserved"]
    assert index.links[3] and 3 not in report.accepted[0]["removedIds"]
    after = capture(source, tuple(index.placements.values()), bounds, reference=baseline.views)
    top = depth_measurement(after.views["top"], after.source_normals, after.body_normals)
    assert top["combinedDepthLossMm"] == pytest.approx(0, abs=1e-9)


def test_supported_rectangular_overhang_recovers_visible_cell() -> None:
    allowed = np.zeros((2, 1, 2), dtype=bool)
    allowed[1, 0, 0] = True
    allowed[:, 0, 1] = True
    base, block = part("3024", x=1), part("3024", x=1, z=1)
    bridge = part("3023", z=1)
    source, bounds = reference((base, bridge), allowed)
    before = capture(source, (base, block), bounds)
    index = AssemblyIndex.build((base, block), allowed, expanded=True)
    groups = components(index.links)
    report = reconstruct(index, iter([((0, 0, 1), True)]), (before.views,), 2, 64, monotonic() + 30)
    assert len(report.accepted) == 1
    assert tuple(index.placements.values()) == (base, bridge)
    checked, _ = validate_final(index, groups, 2)
    np.testing.assert_array_equal(checked.occupancy, allowed)


def test_two_layer_bond_recovers_a_cell_beyond_direct_support() -> None:
    allowed = np.zeros((3, 1, 3), dtype=bool)
    allowed[2, 0, 0] = True
    allowed[1:, 0, 1] = True
    allowed[:2, 0, 2] = True
    base, original = part("3024", x=2), part("3024", x=2, z=1)
    desired = (base, part("3023", x=1, z=1), part("3023", z=2))
    source, bounds = reference(desired, allowed)
    evidence = capture(source, (base, original), bounds)
    index = AssemblyIndex.build((base, original), allowed, expanded=True)
    groups = components(index.links)
    report = reconstruct(
        index, iter([((0, 0, 2), True)]), (evidence.views,), 3, 64, monotonic() + 30
    )
    assert len(report.accepted) == 1
    assert set(index.placements.values()) == set(desired)
    checked, _ = validate_final(index, groups, 3)
    np.testing.assert_array_equal(checked.occupancy, allowed)
    replay = AssemblyIndex.build((base, original), allowed, expanded=True)
    accepted = json.loads(json.dumps(report.record()))["accepted"]
    restore_patches(replay, accepted, 3)
    assert replay.placements == index.placements and replay.links == index.links
    np.testing.assert_array_equal(replay.owners, index.owners)
    with pytest.raises(ValueError, match="checkpoint does not match"):
        restore_patches(replay, accepted, 3)


def test_rejected_geometry_keeps_index_exact_and_bounds_work() -> None:
    allowed = np.ones((4, 1, 7), dtype=bool)
    stock = (part("3622"), part("3622", z=3), part("3024", x=2, z=6))
    source, bounds = reference(stock, allowed)
    evidence = capture(source, stock, bounds)
    index = AssemblyIndex.build(stock, allowed, expanded=True)
    expected = (
        index.owners.copy(),
        index.placements.copy(),
        {key: links.copy() for key, links in index.links.items()},
        index.lineage.copy(),
        index.next_id,
    )
    slope = (part("11477", z=3), part("3005", x=2, z=3))
    assert index.replace({1}, slope, 3) == "part cap"
    assert index.replace({1}, (part("4286", angle=180, z=3),), 3) == "lost direct support"
    gain, rays, _ = patch_gain(index, {1}, slope, (evidence.views,))
    assert rays > 6 and gain < 0
    result = reconstruct(
        index, iter([((0, 0, 4), False)]), (evidence.views,), 8, 1, monotonic() - 1
    )
    assert result.stop_reason == "deadline" and result.attempts == 0
    result = reconstruct(
        index, iter([((0, 0, 4), False)]), (evidence.views,), 8, 1, monotonic() + 5
    )
    assert result.stop_reason == "attempt limit" and result.attempts == 1
    np.testing.assert_array_equal(index.owners, expected[0])
    assert (index.placements, index.links, index.lineage, index.next_id) == expected[1:]
