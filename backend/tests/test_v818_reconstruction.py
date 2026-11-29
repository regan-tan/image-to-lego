"""Finite owner expansion and geometry-gated acceptance."""

import numpy as np

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v813_coverage import center_occupancy, stock_shapes
from app.conversion.v814_retiling import OwnerRegion, Restructuring, SearchBudget, regional_search
from app.conversion.v815_support import ascending_reachability
from app.conversion.v816_dependencies import (
    RouteLimits,
    Witness,
    extract_region,
    prototypes,
    route_witnesses,
)
from scripts.v818_benchmark import authored_rejection


def stock(code: str, x: int, z: int):
    shape = next(
        choice for choice in stock_shapes() if choice.part.part_id == code and not choice.angle
    )
    return shape.place((x, 0, z), DEFAULT_COLOR)


def test_explicit_owner_budget_and_authored_rejection_preserve_the_snapshot():
    parts = (stock("3023", 0, 0), stock("3024", 0, 1), stock("3024", 1, 1), stock("3024", 0, 2))
    allowed = np.ones((2, 1, 3), dtype=bool)
    baseline = AssemblyIndex.build(parts, allowed, expanded=True)
    region = OwnerRegion(
        (slice(0, 2), slice(0, 1), slice(1, 3)),
        frozenset({1, 2, 3}),
        ((stock("3023", 0, 1), stock("3023", 0, 2)),),
    )
    original_owners = baseline.owners.copy()
    original_links = {i: neighbors.copy() for i, neighbors in baseline.links.items()}
    missing = allowed & ~center_occupancy(baseline)
    priority = missing.astype(np.uint8) * 24
    empty = np.zeros_like(allowed)
    rejection = regional_search(
        baseline,
        (1, 0, 2),
        missing.astype(np.uint8),
        missing,
        4,
        "cp-sat",
        region=region,
        budget=SearchBudget(owners=2),
        surface_priority=priority,
    )
    assert rejection["status"] == "whole-owner regional limit"
    nominal = regional_search(
        baseline,
        (1, 0, 2),
        missing.astype(np.uint8),
        missing,
        4,
        "cp-sat",
        region=region,
        budget=SearchBudget(owners=3),
        surface_priority=priority,
        restructuring=Restructuring(allowed, empty, empty, lambda *_: "authored regression", True),
    )
    assert nominal["rejections"] == {"authored regression": 1}
    assert np.array_equal(baseline.owners, original_owners)
    assert baseline.links == original_links
    assert tuple(baseline.placements.values()) == parts
    accepted = regional_search(
        baseline,
        (1, 0, 2),
        missing.astype(np.uint8),
        missing,
        4,
        "cp-sat",
        region=region,
        budget=SearchBudget(owners=3),
        surface_priority=priority,
        restructuring=Restructuring(allowed, empty, empty, require_all_exact_contacts=True),
    )
    assert accepted["status"] == "accepted"
    assert accepted["preservedExternalEngagements"] == accepted["requiredExternalEngagements"]
    assert center_occupancy(baseline).all()


def test_route_limits_and_inherited_owner_exclusion():
    parts = (stock("3023", 0, 0), stock("3024", 0, 1), stock("3024", 1, 1))
    allowed = np.ones((2, 1, 3), dtype=bool)
    assembly = AssemblyIndex.build(parts, allowed, expanded=True)
    missing = allowed & ~center_occupancy(assembly)
    _, planes = ascending_reachability(allowed, prototypes())
    rejected: dict[str, int] = {}
    _, inspected = route_witnesses(
        assembly,
        allowed,
        (0, 0, 2),
        missing,
        missing,
        planes,
        limits=RouteLimits(proposals=14),
        rejections=rejected,
    )
    assert 0 < inspected <= 14
    assert rejected
    route = Witness(
        (stock("3023", 0, 1), stock("3024", 0, 2)), 0, frozenset({1, 2}), frozenset({(0, 0, 2)})
    )
    assert extract_region(assembly, (route,)).problem is not None
    limited = extract_region(assembly, (route,), excluded_owners=frozenset({1}))
    assert limited.problem is None
    assert limited.records["excluded"] == [{"anchor": 0, "reason": "immutable inherited material"}]


def test_authored_depth_and_colour_guard_cannot_be_bypassed_by_positive_total():
    front = {
        "combinedLossSum": 100.0,
        "silhouetteIoU": 0.9,
        "normalDiscrepancyDegrees": 10.0,
        "meanCiede2000": 3.0,
    }
    decent = {**front, "combinedLossSum": 50.0}
    rejected = {**decent, "meanCiede2000": 3.3}
    assert (
        authored_rejection(
            {
                "authoredDepthGainMmRays": 100.0,
                "views": {"front": {"before": front, "after": rejected}},
            }
        )
        == "authored meanCiede2000 regression (front)"
    )
    assert (
        authored_rejection(
            {
                "authoredDepthGainMmRays": 0.0,
                "views": {"front": {"before": front, "after": front}},
            }
        )
        == "no positive authored depth gain"
    )
    assert (
        authored_rejection(
            {
                "authoredDepthGainMmRays": 50.0,
                "views": {"front": {"before": front, "after": decent}},
            }
        )
        is None
    )
