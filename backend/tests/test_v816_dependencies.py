"""Regression tests for connector dependency witnesses and whole-owner extraction."""

from argparse import Namespace

import numpy as np
import pytest

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.v83_mechanics import AssemblyIndex, body_cells, eligible_parts
from app.conversion.v85_foundation import build_foundation, validate_foundation
from app.conversion.v813_coverage import center_occupancy, stock_shapes
from app.conversion.v814_retiling import OwnerRegion, Restructuring, regional_search
from app.conversion.v815_support import ascending_reachability
from app.conversion.v816_dependencies import (
    Witness,
    blocking_owners,
    extract_region,
    near_cell,
    prototypes,
    route_witnesses,
)
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v816 import principal
from scripts.v89_principal import _ground_interfaces


def stock(part_id, cell):
    shape = next(s for s in stock_shapes() if s.part.part_id == part_id and s.angle == 0)
    return shape.place(cell, DEFAULT_COLOR)


def test_body_conflict_and_conservative_envelope_reservation_are_distinct():
    slope = BrickPlacement(eligible_parts(expanded=True)["4286"], GridPosition(0, 0, 0), 0)
    allowed = np.ones((4, 2, 5), dtype=bool)
    assembly = AssemblyIndex.build((slope,), allowed, expanded=True)
    assert blocking_owners(assembly, stock("3024", (0, 0, 2))) == (frozenset(), frozenset({0}))
    assert blocking_owners(assembly, stock("3024", (1, 0, 1))) == (frozenset({0}), frozenset())
    assert blocking_owners(assembly, stock("3024", (3, 0, 0))) == (frozenset(), frozenset())


def test_mixed_body_intrinsic_scan_excludes_empty_hull_centres_and_disconnected_cells():
    shapes = prototypes(specialized=True)
    assert any(p.brick_type.shape != "rectangular" for p in shapes)
    allowed = np.zeros((6, 3, 5), dtype=bool)
    allowed[0, 1, :3] = True
    allowed[5, 1, 3] = True
    reached, planes = ascending_reachability(allowed, shapes)
    assert reached[0, 1, :3].all()
    assert not reached[5, 1, 3]
    assert not planes[5, 1, 3]
    for part in near_cell((3, 1, 3), shapes):
        offset = (3 - part.position.x, 1 - part.position.y, 3 - part.position.z)
        assert body_cells(part, positive_volume=False)[offset]


def layered():
    parts = (
        stock("3023", (0, 0, 0)),
        stock("3024", (0, 0, 1)),
        stock("3024", (1, 0, 1)),
        stock("3024", (0, 0, 2)),
    )
    allowed = np.zeros((3, 1, 3), dtype=bool)
    allowed[:2, :, :] = True
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    return parts, allowed, index


def test_routes_have_exact_alternatives_and_refresh_after_a_transaction():
    _, allowed, index = layered()
    _, planes = ascending_reachability(allowed, prototypes())
    seed = (1, 0, 2)
    missing = allowed & ~center_occupancy(index)
    routes, _ = route_witnesses(index, allowed, seed, missing, missing, planes)
    assert len(routes) >= 2
    assert any(route.blockers for route in routes)
    for route in routes:
        assert all(route.record(index)["engagementsLdu"])
        assert route.anchor not in route.blockers
    replacement = (stock("3023", (0, 0, 2)),)
    assert index.replace({3}, replacement, 5) is None
    assert index.replace({2}, (stock("3024", (0, 0, 1)),), 5) == "body collision"
    assert center_occupancy(index)[seed]
    refreshed, _ = route_witnesses(
        index, allowed, seed, allowed & ~center_occupancy(index), missing, planes
    )
    assert refreshed
    assert all(3 not in route.blockers for route in refreshed)


def test_extraction_preserves_retained_foundation_and_records_shared_stock():
    original, allowed, index = layered()
    base = stock("3023", (0, 0, 1))
    right = stock("3024", (1, 0, 2))
    left = stock("3024", (0, 0, 2))
    choices = (
        Witness((base, right), 0, frozenset({1, 2}), frozenset({(1, 0, 2)})),
        Witness((base, left), 0, frozenset({1, 2, 3}), frozenset()),
    )
    region = extract_region(index, choices)
    assert region.problem is not None
    assert region.problem.owners == {1, 2, 3}
    assert region.records["sharedCandidateStock"]
    assert all(row["retained"] == 0 for row in region.records["retainedInterfaces"])
    immutable = OwnerRegion(region.problem.bounds, frozenset({0}), ((base,),))
    classes = np.zeros(allowed.shape, dtype=np.uint8)
    result = regional_search(index, (1, 0, 2), classes, allowed, 4, "cp-sat", region=immutable)
    assert result["status"] == "immutable or partial regional owner"
    assert tuple(index.placements.values()) == original


@pytest.mark.parametrize("r2", [False, True])
def test_dependency_bundles_reuse_bounded_solver_and_review_rolls_back(r2):
    original, allowed, index = layered()
    ground = build_foundation(index, 10, max_footprint_cells=16)
    engagements = _ground_interfaces(index, ground)
    region = OwnerRegion(
        (slice(0, 2), slice(0, 1), slice(1, 3)),
        frozenset({1, 2, 3}),
        ((stock("3023", (0, 0, 1)), stock("3023", (0, 0, 2))),),
    )
    classes = np.zeros(allowed.shape, dtype=np.uint8)
    classes[1, 0, 2] = 1
    empty = np.zeros_like(allowed)
    if r2:
        rejection = regional_search(
            index,
            (1, 0, 2),
            classes,
            classes == 1,
            3,
            "cp-sat",
            region=region,
            restructuring=Restructuring(allowed, empty, empty, lambda *_: "frozen appearance"),
        )
        assert rejection["rejections"] == {"frozen appearance": 1}
        assert tuple(index.placements.values()) == original
    committed = regional_search(
        index,
        (1, 0, 2),
        classes,
        classes == 1,
        3,
        "cp-sat",
        region=region,
        restructuring=Restructuring(allowed, empty, empty) if r2 else None,
    )
    assert committed["status"] == "accepted"
    assert committed["routeBundleSizes"] == [2]
    assert committed["adaptiveRecovered"] == 1
    assert committed["netParts"] == -1
    assert np.array_equal(center_occupancy(index), allowed)
    assert _ground_interfaces(index, ground) == engagements
    assert validate_foundation(index, ground, 10)[1].passed


def test_principal_preserves_arm_b_when_fresh_gate_fails(tmp_path):
    _write(tmp_path / "regional-decision.json", {"runPrincipal": False})
    principal(Namespace(output=tmp_path))
    decision = _json(tmp_path / "principal-decision.json")
    assert decision["bestEvaluatedPrincipal"] == "V8.15 Arm B"
    assert decision["selected"] == "V8.9"
    assert not (tmp_path / "dependency-reconstruction").exists()
