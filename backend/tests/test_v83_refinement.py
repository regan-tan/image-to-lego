"""Deterministic fixtures for the offline V8.3 refinement contract."""

import json
import struct
from pathlib import Path
from time import monotonic

import numpy as np
import pytest

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY
from app.conversion.geometry_first_v8 import CELL_MM, ResourceExhausted, SourceGeometry
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_appearance import SourceAppearance, linear_to_srgb, srgb_to_linear
from app.conversion.v8_inspection import _save_visual_glb, assembly_surface
from app.conversion.v8_outputs import model_export
from app.conversion.v83_mechanics import (
    AssemblyIndex,
    body_overlap,
    components,
    inside_protection,
    validate_final,
)
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v83_refinement import (
    ReplacementReport,
    fit_slopes,
    fit_views,
    rectangle_splits,
    slope_gain,
    split_colours,
)
from app.conversion.v83_surface import (
    apply_colour,
    assembly_bodies,
    capture,
    choose,
    delta_e,
    depth_measurement,
    evaluate_colours,
)


def placement(part: str, x: int = 0, y: int = 0, z: int = 0, r: int = 0) -> core.BrickPlacement:
    return core.BrickPlacement(PART_BY_ID[part], core.GridPosition(x, y, z), r)


def source_for(
    placements: tuple[core.BrickPlacement, ...], allowed: np.ndarray, texture: bool = False
) -> tuple[SourceGeometry, np.ndarray]:
    triangles, owners = assembly_bodies(placements)
    faces = np.arange(triangles.size // 3).reshape(-1, 3)
    appearance = None
    if texture:
        uv = np.empty((len(faces), 3, 2))
        uv[..., 0] = np.where(owners == max(owners), 0.75, 0.25)[:, None]
        uv[..., 1] = 0.5
        rgb = np.array([[COLORS_BY_KEY["red"].rgb, COLORS_BY_KEY["blue"].rgb]])
        appearance = SourceAppearance("synthetic texture", (1, 1, 1), uv, rgb, (33071, 33071), True)
    source = SourceGeometry(
        triangles.reshape(-1, 3),
        faces,
        faces,
        core.GridSize(*allowed.shape),
        True,
        {},
        appearance,
    )
    return source, np.array(((0, 0, 0), np.asarray(allowed.shape) * CELL_MM))


def test_linear_texture_bilinear_and_ciede2000() -> None:
    values = np.array((0.0, 0.02, 0.5, 1.0))
    np.testing.assert_allclose(linear_to_srgb(srgb_to_linear(values)), values)
    sampler = SourceAppearance(
        "fixture",
        (1, 1, 1),
        np.array([[(0.0, 0.25), (1.0, 0.25), (0.5, 0.75)]]),
        np.array([[[0, 0, 0], [255, 255, 255]], [[255, 0, 0], [255, 0, 0]]]),
        (33071, 33071),
    )
    np.testing.assert_array_equal(
        sampler.sample(np.array([0, 0]), np.array([[0.5, 0.5, 0], [0, 0, 1]])),
        [[188, 188, 188], [255, 0, 0]],
    )
    assert float(
        delta_e(np.array([50, 2.6772, -79.7751]), np.array([50, 0, -82.7485]))
    ) == pytest.approx(2.0425, abs=5e-5)


def test_catalogue_restricts_pairs_and_retains_verified_fallback() -> None:
    allowed = np.ones((2, 1, 1), dtype=bool)
    part = placement("3023")
    source, bounds = source_for((part,), allowed)
    evidence = capture(source, (part,), bounds)
    assert evidence.visible.tolist() == [True]
    assert len(evidence.samples.owner) == 0
    assert evidence.rejected["materialUnavailable"] > 0
    assert choose(part, np.empty(0, dtype=int), evidence.samples).color.key == "light_bluish_gray"
    sand_red = REFINEMENT_COLORS_BY_KEY["sand_red"]
    assert verified(part.brick_type, sand_red)
    assert not verified(PART_BY_ID["3024"], sand_red)


def test_colour_split_is_deterministic_volume_preserving_and_bounded() -> None:
    allowed = np.ones((2, 1, 4), dtype=bool)
    base, top = placement("3023"), placement("3004", z=1)
    children = (placement("3005", z=1), placement("3005", x=1, z=1))
    source, bounds = source_for((base, *children), allowed, texture=True)
    before = capture(source, (base, top), bounds)
    corrected = tuple(
        apply_colour(p, choose(p, rows, before.samples).color)
        for p, rows in zip((base, top), before.samples.for_parts(2), strict=True)
    )
    assert rectangle_splits(top)[0] == children
    smaller_cap = AssemblyIndex.build(corrected, allowed)
    denied = split_colours(smaller_cap, before, 2, 8, monotonic() + 10, None)
    assert denied.rejected["part cap"] >= 1
    revised = []
    for _ in range(2):
        index = AssemblyIndex.build(corrected, allowed)
        old_groups = components(index.links)
        report = split_colours(index, before, 3, 8, monotonic() + 10, None)
        accepted = tuple(index.placements.values())
        revised.append(accepted)
        assert len(report.accepted) == 1
        assert {p.color for p in accepted if p.position.z == 1} == {"red", "blue"}
        checked, details = validate_final(index, old_groups, 3)
        assert checked.passed and details["originalPartitionPreserved"]
        assert checked.occupancy.all()
        after = capture(source, accepted, bounds, reference=before.views)
        assert (
            evaluate_colours(accepted, after)["meanCiede2000"]
            < (evaluate_colours(corrected, before)["meanCiede2000"])
        )
    assert revised[0] == revised[1]


@pytest.mark.parametrize("rotation,low", [(0, (0, 0)), (90, (0, 2)), (180, (2, 0)), (270, (0, 0))])
def test_slope_geometry_collision_and_protected_space(rotation: int, low: tuple[int, int]) -> None:
    slope = placement("4286", r=rotation)
    free = placement("3024", *low, z=2)
    colliding = placement("3024", *low, z=1)
    assert not body_overlap(slope, free)
    assert not body_overlap(free, slope)
    assert body_overlap(slope, colliding)
    allowed = np.ones((3, 3, 3), dtype=bool)
    allowed[*low, 2] = False
    assert inside_protection(slope, allowed)
    allowed[*low, 1] = False
    assert not inside_protection(slope, allowed)


def test_slope_fit_uses_continuous_rays_and_preserves_connectors(tmp_path: Path) -> None:
    allowed = np.ones((3, 1, 6), dtype=bool)
    lower, box, slope = placement("3622"), placement("3622", z=3), placement("4286", z=3)
    source, bounds = source_for((lower, slope), allowed)
    before = capture(source, (lower, box), bounds)
    index = AssemblyIndex.build((lower, box), allowed)
    groups = components(index.links)
    report = fit_slopes(index, before, None, 4, 12, monotonic() + 10)
    assert len(report.accepted) == 1
    assert index.placements[index.next_id - 1] == slope
    checked, details = validate_final(index, groups, 4)
    assert checked.passed and checked.connection_edges == 1
    assert checked.occupancy.sum() < allowed.sum()
    assert details["originalPartitionPreserved"]
    final = tuple(index.placements.values())
    after = capture(source, final, bounds, reference=before.views)
    prior_depth = depth_measurement(before.views["top"], before.source_normals, before.body_normals)
    depth = depth_measurement(after.views["top"], after.source_normals, after.body_normals)
    assert depth["combinedDepthLossMm"] < prior_depth["combinedDepthLossMm"]
    assert depth["meanNormalAngleDegrees"] == pytest.approx(0, abs=1e-5)

    paint = REFINEMENT_COLORS_BY_KEY["sand_red"]
    coloured = lower, apply_colour(slope, paint)
    model, bom, ldraw = model_export(
        source, "a" * 64, coloured, checked, 4, report.attempts, "completed", refined=True
    )
    assert model["placements"][1]["geometryAsset"] == "4286"
    assert model["placements"][1]["colorId"] == "ldraw:335"
    assert bom["parts"][-1] == {"partId": "4286", "colorId": "ldraw:335", "quantity": 1}
    assert "1 335 50 -48 10 0 0 1 0 1 0 -1 0 0 4286.dat" in ldraw
    visual = assembly_surface(coloured, checked.occupancy, 8_000, refined=True)
    assert visual.representations == ["LDraw", "LDraw"]
    limited = assembly_surface(coloured, checked.occupancy, 28, refined=True)
    assert len(limited.triangles) == 28
    assert limited.representations[1] == "reviewed nonrectangular body hull"
    _save_visual_glb(tmp_path, visual, coloured, "completed")
    data = (tmp_path / "completed-visual-LDraw-and-nominal-proxies.glb").read_bytes()
    chunk_size = struct.unpack_from("<I", data, 12)[0]
    document = json.loads(data[20 : 20 + chunk_size])
    attributes = document["meshes"][0]["primitives"][0]["attributes"]
    assert document["accessors"][attributes["COLOR_0"]]["normalized"]


def test_refinement_rejects_worse_fits_and_lost_support() -> None:
    allowed = np.ones((3, 1, 7), dtype=bool)
    lower, box, slope = placement("3622"), placement("3622", z=3), placement("4286", z=3)
    cap = placement("3024", z=6)
    source, bounds = source_for((lower, box, cap), allowed)
    before = capture(source, (lower, box, cap), bounds)
    gain, _ = slope_gain(slope, {1}, fit_views(before, np.arange(3)))
    assert gain < 0
    index = AssemblyIndex.build((lower, box, cap), allowed)
    assert index.replace({1}, (slope,), 3) == "lost direct support"
    assert tuple(index.placements.values()) == (lower, box, cap)
    assert index.replace({1}, (placement("4286", x=1, z=3),), 3) == "protected space"


def test_incomplete_partition_cap_and_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    allowed = np.ones((4, 1, 6), dtype=bool)
    parts = placement("3622"), placement("4286", z=3), placement("3024", x=3)
    index = AssemblyIndex.build(parts, allowed)
    groups = components(index.links)
    mechanical, details = validate_final(index, groups, 3)
    assert mechanical.components == 2 and not mechanical.passed
    assert details["originalPartitionPreserved"]
    work = ReplacementReport(1)
    assert work.begin(monotonic() + 10) and not work.begin(monotonic() + 10)
    assert work.stop_reason == "attempt limit"
    assert not ReplacementReport(10).begin(monotonic() - 1)
    monkeypatch.setattr("app.conversion.v83_surface.MAX_BODY_TRIANGLES", 11)
    with pytest.raises(ResourceExhausted, match="triangle limit"):
        assembly_bodies(parts)
