"""Regressions for bounded adaptive stock and the scale-aware foundation."""

from collections import Counter

import numpy as np
import pytest

from app.conversion.core import BrickPlacement, GridPosition, GridSize
from app.conversion.geometry_first_v8 import (
    CellClass,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
)
from app.conversion.packing_v8 import pack_volume, validate_assembly
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts
from app.conversion.v85_foundation import build_foundation, validate_foundation
from app.conversion.v812_planning import Features, adaptive_shell, detail_budgets, measure_features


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
