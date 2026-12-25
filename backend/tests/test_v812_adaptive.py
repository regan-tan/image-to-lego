"""Regressions for bounded adaptive stock and the scale-aware foundation."""

from collections import Counter

import numpy as np
import pytest
import trimesh

from app.conversion import core
from app.conversion.core import BrickPlacement, GridPosition, GridSize
from app.conversion.geometry_first_v8 import (
    CellClass,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
    classify_volume,
    prepare_source,
)
from app.conversion.high_fidelity import MAX_SAMPLING_WORK, plan_construction
from app.conversion.packing_v8 import pack_volume, validate_assembly
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts
from app.conversion.v85_foundation import build_foundation, validate_foundation
from app.conversion.v87_boundary import surface_cells
from app.conversion.v812_planning import Features, adaptive_shell, detail_budgets, measure_features
from scripts.check_high_fidelity import audit_high_fidelity


def test_permitted_backing_consolidates_demand_without_expanding_the_body_mask() -> None:
    demand = np.zeros((4, 2, 4), dtype=bool)
    demand[0, :, :3] = demand[-1, :, :3] = True
    allowed = demand.copy()
    allowed[:, :, :3] = True
    old = pack_volume(demand)
    compact = pack_volume(demand, permission=allowed, volume_first=True)
    assert compact.stop_reason is None
    assert len(old.placements) == 2
    assert len(compact.placements) == 1
    check = validate_assembly(compact.placements, allowed, 1)
    assert check.passed
    assert np.array_equal(check.occupancy, allowed)
    assert pack_volume(demand, permission=demand, volume_first=True, max_parts=1).stop_reason == (
        "part cap"
    )
    with pytest.raises(ValueError, match="within material permission"):
        pack_volume(allowed, permission=demand)


def test_adaptive_shell_cannot_consume_historical_hollow_or_exterior() -> None:
    solid = np.ones((10, 10, 15), dtype=bool)
    solid[0] = False
    observed = np.zeros_like(solid)
    observed[1] = True
    volume = SourceVolume(
        np.where(solid, CellClass.INTERIOR, CellClass.EXTERIOR), solid, observed, 0, 0
    )
    features = Features(
        np.zeros(solid.shape, dtype=int), np.ones(1), {}, np.ones(1, dtype=bool), observed
    )
    plan, allowed, historical_shell = adaptive_shell(volume, features)
    assert plan.hollow.any()
    assert not np.any(allowed & (~solid | plan.hollow))
    assert not np.any((plan.shell | plan.reinforcement) & ~allowed)
    assert np.all(plan.shell[observed])
    assert int(plan.shell.sum()) < int(historical_shell.sum())


@pytest.mark.parametrize(
    ("shell_cells", "unreachable", "recovers"),
    [(0, 0, True), (5, 2, False), (4, 2, False), (5, 3, True)],
)
def test_surface_recovery_requires_a_majority_unreachable_or_an_empty_shell(
    shell_cells: int, unreachable: int, recovers: bool
) -> None:
    target = np.zeros((6, 1, 3), dtype=bool)
    target[1 : 1 + shell_cells - unreachable, 0, 0] = True
    target[1 : 1 + unreachable, 0, 2] = True
    volume = SourceVolume(target.astype(int), target, np.zeros_like(target), 0, 0)
    vertices = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1)])
    faces = np.array([(0, 1, 2)])
    source = SourceGeometry(vertices, faces, faces, GridSize(*target.shape), False, {})
    before, _, _ = adaptive_shell(volume, measure_features(source, volume))
    assert np.count_nonzero(before.shell) == shell_cells
    assert np.count_nonzero(before.unreachable_shell) == unreachable

    after, permission = plan_construction(source, volume)
    expected = target.copy()
    expected[0, 0, 0] = recovers
    np.testing.assert_array_equal(after.shell, expected)
    np.testing.assert_array_equal(permission, expected)


def test_surface_recovery_uses_only_the_remaining_sampling_allowance() -> None:
    target = np.zeros((1, 1, 1), dtype=bool)
    vertices = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1)])
    faces = np.array([(0, 1, 2)])
    source = SourceGeometry(vertices, faces, faces, GridSize(*target.shape), False, {})
    within_budget = SourceVolume(target.astype(int), target, target, MAX_SAMPLING_WORK - 1, 0)
    exhausted = SourceVolume(target.astype(int), target, target, MAX_SAMPLING_WORK, 0)

    _, permission = plan_construction(source, within_budget)
    assert permission[0, 0, 0]
    with pytest.raises(ResourceExhausted, match="Boundary triangle/cell operation limit"):
        plan_construction(source, exhausted)
    assert not target.any()


def test_surface_cells_include_face_contacts_and_exclude_aabb_only_cells() -> None:
    triangles = np.array(
        [
            [(1, 1, 3.2), (12, 1, 3.2), (1, 12, 3.2)],
            [(17, 1, 1), (18, 1, 1), (19, 1, 1)],
        ]
    )
    surface = surface_cells(triangles, (3, 2, 2), max_operations=8)

    assert np.argwhere(surface).tolist() == [
        [0, 0, 0],
        [0, 0, 1],
        [0, 1, 0],
        [0, 1, 1],
        [1, 0, 0],
        [1, 0, 1],
    ]


@pytest.mark.parametrize("open_stem", [False, True])
def test_high_fidelity_recovers_a_sub_stud_support_missed_by_center_scans(open_stem: bool) -> None:
    stem = trimesh.creation.box(extents=(1, 23, 1))
    stem.apply_translation((0.5, 11.5, -0.5))
    if open_stem:
        stem.update_faces(stem.face_normals[:, 1] != 1)
    upper = trimesh.creation.box(extents=(48, 10, 16))
    upper.apply_translation((24, 26, -8))
    raw = trimesh.util.concatenate([stem, upper]).export(file_type="glb")
    assert isinstance(raw, bytes)
    source = prepare_source(raw, width_studs=6)
    volume = classify_volume(source)
    assert source.watertight is not open_stem
    assert volume.target.any()
    assert not volume.target[:, :, 0].any()

    cap = 80
    model = core.convert_glb(
        raw,
        core.ConversionSettings(
            target_parts=cap, max_parts=cap, algorithm_version=core.HIGH_FIDELITY_V8
        ),
    )
    stats = model.metadata.high_fidelity
    assert stats is not None
    assert stats.foundation_parts < model.part_count <= cap
    assert model.metadata.grid_size == source.grid
    assert model.dimensions.height_plates >= source.grid.height_plates
    assert stats.missing_target_cells < stats.target_cells / 2
    audit = audit_high_fidelity(raw, model, cap)
    assert audit["grounded"] == model.part_count
    assert audit["cavityExceptions"] == 0


def test_surface_recovery_keeps_existing_cavities_even_where_a_triangle_crosses_them() -> None:
    solid = np.zeros((10, 6, 12), dtype=bool)
    solid[:, :, 2:] = True
    volume = SourceVolume(
        np.where(solid, CellClass.INTERIOR, CellClass.EXTERIOR),
        solid,
        np.zeros_like(solid),
        0,
        0,
    )
    vertices = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (12, 18, 20), (24, 18, 20), (18, 22, 20)])
    faces = np.array([(0, 1, 2), (3, 4, 5)])
    source = SourceGeometry(vertices, faces, faces, GridSize(*solid.shape), True, {})
    before, allowed, _ = adaptive_shell(volume, measure_features(source, volume))
    assert before.hollow[2, 2, 6]

    after, recovered = plan_construction(source, volume)
    np.testing.assert_array_equal(after.hollow, before.hollow)
    assert not (recovered & before.hollow).any()
    assert np.argwhere(recovered & ~allowed).tolist() == [[0, 0, 0]]


def test_detail_reserve_is_deterministic_and_excludes_low_priority_regions() -> None:
    features = Features(
        np.empty(0), np.array([1, 2, 0.5]), {}, np.array([True, True, False]), np.empty(0)
    )
    assert detail_budgets(features, Counter({0: 2, 1: 2, 2: 50}), 7) == {0: 2, 1: 5}
    assert detail_budgets(features, Counter({0: 2, 1: 2, 2: 50}), 0) == {0: 0, 1: 0}


def test_normal_variation_prioritises_a_corner_at_either_end_of_the_grid() -> None:
    solid = np.zeros((12, 2, 5), dtype=bool)
    solid[0:2] = solid[8:10] = True
    volume = SourceVolume(np.zeros_like(solid), solid, solid.copy(), 0, 0)
    plane = np.array([[0, 0, 0], [4, 0, 0], [0, 4, 0]])
    vertical = np.array([[0, 0, 0], [0, 0, 4], [4, 0, 0]])
    faces = np.arange(12).reshape(-1, 3)
    for corner_x, flat_x in ((0, 64), (64, 0)):
        vertices = np.concatenate(
            (
                plane + (corner_x, 0, 0),
                vertical + (corner_x, 0, 0),
                plane + (flat_x, 0, 0),
                plane + (flat_x, 0, 0),
            )
        )
        source = SourceGeometry(vertices, faces, faces, GridSize(12, 2, 5), False, {})
        features = measure_features(source, volume)
        corner = features.region_ids[corner_x // 8, 0, 0]
        flat = features.region_ids[flat_x // 8, 0, 0]
        assert features.measurements["normalVariation"][corner] > 0
        assert features.measurements["normalVariation"][flat] == 0
        assert features.scores[corner] > features.scores[flat]


def test_paired_foundation_bonds_attach_a_large_grid_with_fewer_parts() -> None:
    stock = eligible_parts(expanded=True)["3024"]
    target = np.zeros((96, 96, 1), dtype=bool)
    contacts = ((0, 0), (95, 0), (0, 2), (95, 2), (95, 95))
    parts = tuple(BrickPlacement(stock, GridPosition(x, y, 0), 0) for x, y in contacts)
    for x, y in contacts:
        target[x, y, 0] = True
    subject = AssemblyIndex.build(parts, target, expanded=True)
    with pytest.raises(ResourceExhausted, match="footprint"):
        build_foundation(subject, 400)
    legacy = build_foundation(subject, 400, max_footprint_cells=96**2)
    compact = build_foundation(subject, 400, max_footprint_cells=96**2, consolidate_bonds=True)
    assert len(compact.placements) < len(legacy.placements)
    final, result, diagnostics = validate_foundation(subject, compact, 400)
    assert len(final) <= 400
    assert result.passed and not result.isolated
    assert diagnostics["attachedGroundPlacements"] == len(contacts)
