"""Deterministic regressions for reserved routes and demand-preserving retiling."""

from argparse import Namespace

import numpy as np
import pytest

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.core import GridSize
from app.conversion.geometry_first_v8 import CellClass, SourceGeometry, SourceVolume
from app.conversion.packing_v8 import pack_volume, validate_assembly
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v85_foundation import build_foundation, validate_foundation
from app.conversion.v812_planning import Features, adaptive_shell
from app.conversion.v813_coverage import center_occupancy, stock_shapes
from app.conversion.v814_retiling import Restructuring, contacts, regional_search
from app.conversion.v815_support import intrinsic_reachability, plan_route
from scripts import run_geometry_first_v815
from scripts.run_geometry_first_v88 import _write
from scripts.run_geometry_first_v812 import selection_failures
from scripts.run_geometry_first_v815 import compare_principals, missing_components
from scripts.v89_principal import _ground_interfaces


def stock(part_id):
    return next(p for p in stock_shapes() if p.part.part_id == part_id and p.angle == 0)


def test_intrinsic_reachability_requires_real_ascending_planes():
    allowed = np.zeros((4, 1, 4), dtype=bool)
    allowed[0, 0, 0:2] = True
    allowed[1, 0, 1:3] = True
    allowed[2, 0, 2] = True
    allowed[3, 0, 3] = True
    expected = allowed.copy()
    expected[3, 0, 3] = False
    assert np.array_equal(intrinsic_reachability(allowed), expected)
    labels, bounds = missing_components(allowed)
    assert len(bounds) == 2
    assert labels[2, 0, 2] != labels[3, 0, 3]


def test_reserved_dependency_chain_shares_exact_connector_planes():
    allowed = np.zeros((4, 1, 3), dtype=bool)
    allowed[:3, 0, 0] = True
    allowed[:, 0, 1] = True
    allowed[[0, 3], 0, 2] = True
    ground = stock("3623").place((0, 0, 0), DEFAULT_COLOR)
    control = AssemblyIndex.build((ground,), allowed, expanded=True)
    priority = np.zeros_like(allowed, dtype=np.uint8)
    priority[[0, 3], 0, 2] = 4
    route = plan_route(control, allowed, (3, 0, 2), priority, set(), fixed_layout=False)
    assert route == plan_route(control, allowed, (3, 0, 2), priority, set(), fixed_layout=False)
    assert len(route.dependents) == 2
    assert route.fixed_anchor == ground
    support = next(p for p in route.placements if p.position.z == 1)
    assert all(control.supports(support, consumer) for consumer in route.dependents)
    for consumer in route.dependents:
        assert {(point, True) for point, male in contacts(consumer) if not male} & contacts(support)
    packed = pack_volume(priority > 0, permission=allowed, reserved=route.placements)
    assert set(packed.constructed_reservations) == set(route.placements)
    measured = validate_assembly(packed.placements, allowed, 4)
    assert measured.passed and measured.occupancy[priority > 0].all()
    capped = pack_volume(priority > 0, permission=allowed, reserved=route.placements, max_parts=2)
    assert capped.stop_reason == "part cap"
    assert len(capped.placements) == 2


def test_unsupported_reservation_does_not_install():
    allowed = np.ones((2, 1, 4), dtype=bool)
    target = np.zeros_like(allowed)
    target[0, 0, 3] = True
    upper = stock("3024").place((0, 0, 3), DEFAULT_COLOR)
    result = pack_volume(target, permission=allowed, reserved=(upper,))
    assert not result.constructed_reservations
    assert not result.placements


def test_restructuring_removes_only_redundant_stock_and_preserves_exact_ground():
    plate = stock("3024")
    parts = (
        stock("3023").place((0, 0, 0), DEFAULT_COLOR),
        stock("3023").place((0, 0, 1), DEFAULT_COLOR),
        plate.place((0, 0, 2), DEFAULT_COLOR),
        plate.place((0, 0, 3), DEFAULT_COLOR),
    )
    allowed = np.zeros((3, 1, 4), dtype=bool)
    allowed[0, 0, :] = True
    allowed[1, 0, :2] = True
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    mandatory = allowed.copy()
    mandatory[1, 0, 1] = False
    empty = np.zeros_like(allowed)
    classes = np.zeros_like(allowed, dtype=np.uint8)
    foundation = build_foundation(index, 10, max_footprint_cells=16)
    engagements = _ground_interfaces(index, foundation)
    rejected = regional_search(
        index,
        (0, 0, 2),
        classes,
        empty,
        4,
        "cp-sat",
        restructuring=Restructuring(mandatory, empty, empty, lambda *_: "appearance"),
        require_savings=True,
    )
    assert rejected["rejections"] == {"appearance": 1}
    assert tuple(index.placements.values()) == parts
    # The second stud of the ground receiver is a frozen interface, so
    # optional stock directly engaged at that coordinate must still remain.
    exact = regional_search(
        index,
        (0, 0, 2),
        classes,
        empty,
        4,
        "cp-sat",
        restructuring=Restructuring(mandatory, empty, empty),
        require_savings=True,
    )
    assert exact["status"] == "accepted"
    assert exact["removedOldCellCentres"] == 0
    assert not exact["releasedExternalEngagements"]
    assert _ground_interfaces(index, foundation) == engagements
    assert validate_foundation(index, foundation, 10)[1].passed


def test_optional_reinforcement_removal_keeps_covered_mandatory_cells():
    plate = stock("3024")
    parts = (
        stock("3023").place((0, 0, 0), DEFAULT_COLOR),
        stock("3023").place((0, 0, 1), DEFAULT_COLOR),
        stock("3023").place((0, 0, 2), DEFAULT_COLOR),
        plate.place((0, 0, 3), DEFAULT_COLOR),
        plate.place((0, 0, 4), DEFAULT_COLOR),
    )
    allowed = np.zeros((3, 1, 5), dtype=bool)
    allowed[0, 0, :] = True
    allowed[1, 0, :3] = True
    mandatory = allowed.copy()
    mandatory[1, 0, 2] = False
    empty = np.zeros_like(allowed)
    classes = np.zeros_like(allowed, dtype=np.uint8)
    original = AssemblyIndex.build(parts, allowed, expanded=True)
    exact = regional_search(original, (0, 0, 3), classes, empty, 5, "cp-sat", require_savings=True)
    assert exact["status"] == "accepted"
    assert center_occupancy(original)[1, 0, 2]

    for count_as_required in (False, True):
        index = AssemblyIndex.build(parts, allowed, expanded=True)
        backing = empty.copy()
        backing[1, 0, 2] = count_as_required
        refined = regional_search(
            index,
            (0, 0, 3),
            classes,
            empty,
            5,
            "cp-sat",
            restructuring=Restructuring(mandatory, backing, backing),
            require_savings=True,
        )
        assert refined["status"] == "accepted"
        occupied = center_occupancy(index)
        assert occupied[mandatory].all()
        assert bool(occupied[1, 0, 2]) == count_as_required
        assert not occupied[~allowed].any()


def test_diagnostic_ranking_keeps_independently_verified_checkpoint(tmp_path):
    initial = tmp_path / "arm-c/before"
    final = tmp_path / "arm-c"
    initial.mkdir(parents=True)
    for path, audit in ((initial, True), (final, False)):
        _write(path / "result.json", {"gatesFailed": ["adaptive coverage"], "parts": 5})
        _write(
            path / "material-accounting.json",
            {
                "adaptive": {
                    "full": {
                        "shell": {"missing": 1},
                        "reinforcement": {"missing": 0},
                    }
                }
            },
        )
        _write(path / "global-allocation.json", {"historicalRequirements": {}})
        _write(
            path / "fidelity.json",
            {
                "summary": {
                    "head": {"normalizedDepthPercent": 0.7},
                    "full": {"normalizedDepthPercent": 1.0},
                }
            },
        )
        _write(path / "mechanical-validation.json", {"passed": True})
        _write(
            path / "export-audit.json",
            {"canonicalLDrawInventoryAgree": True, "glbGeometryAndPaletteRoundTripVerified": audit},
        )
    result = compare_principals(Namespace(output=tmp_path))
    assert result["bestFresh"] == "arm-c/before"
    assert result["selected"] == "V8.9"


def test_demand_restructure_changes_only_equivalent_retained_interface():
    single, double = stock("3024"), stock("3023")
    parts = (
        double.place((0, 0, 0), DEFAULT_COLOR),
        single.place((0, 0, 1), DEFAULT_COLOR),
        single.place((1, 0, 1), "black"),
        single.place((0, 0, 2), "white"),
        single.place((0, 0, 3), DEFAULT_COLOR),
        double.place((0, 0, 4), DEFAULT_COLOR),
    )
    allowed = np.ones((2, 1, 5), dtype=bool)
    mandatory = allowed.copy()
    mandatory[0, 0, 2:4] = False
    classes = np.zeros_like(allowed, dtype=np.uint8)
    classes[1, 0, 2:4] = 1
    empty = np.zeros_like(allowed)
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    foundation = build_foundation(index, 10, max_footprint_cells=16)
    ground = _ground_interfaces(index, foundation)
    result = regional_search(
        index,
        (1, 0, 1),
        classes,
        classes == 1,
        4,
        "cp-sat",
        restructuring=Restructuring(mandatory, empty, empty),
        require_savings=True,
    )
    assert result["status"] == "accepted"
    assert result["adaptiveRecovered"] == 2
    assert result["removedOldCellCentres"] == 2
    assert {owner for owner, _ in result["releasedExternalEngagements"]} == {5}
    assert {owner for owner, _ in result["introducedExternalEngagements"]} == {5}
    assert index.placements[5] == parts[5]
    assert _ground_interfaces(index, foundation) == ground
    assert validate_foundation(index, foundation, 10)[1].passed


def test_dependency_bundle_keeps_support_outside_ordinary_shortlist():
    single = stock("3024")
    parts = (
        stock("3023").place((0, 0, 0), DEFAULT_COLOR),
        *(single.place(cell, DEFAULT_COLOR) for cell in ((0, 0, 1), (1, 0, 1), (0, 0, 2))),
    )
    allowed = np.zeros((3, 1, 3), dtype=bool)
    allowed[:2, 0, :] = True
    empty = np.zeros_like(allowed)
    classes = np.zeros_like(allowed, dtype=np.uint8)
    classes[1, 0, 2] = 1
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    selected = regional_search(
        index,
        (1, 0, 2),
        classes,
        classes == 1,
        4,
        "cp-sat",
        candidate_limit=5,
        restructuring=Restructuring(allowed, empty, empty),
    )
    assert selected["status"] == "accepted"
    assert selected["generatedCandidates"] == 5
    assert selected["dependencyBundlesOutsideOrdinaryShortlist"] == 1
    assert selected["demandCandidatesWithDependenciesLost"] == 0
    assert center_occupancy(index)[1, 0, 2]


def test_common_mask_replay_verifies_both_archives(tmp_path, monkeypatch):
    solid = np.ones((7, 7, 10), dtype=bool)
    observed = np.zeros_like(solid)
    observed[0] = True
    volume = SourceVolume(np.full(solid.shape, CellClass.INTERIOR), solid, observed, 0, 0)
    empty = np.empty((0, 3))
    source = SourceGeometry(empty, empty, empty, GridSize(7, 7, 10), True, {})
    features = Features(
        np.zeros(solid.shape, dtype=int), np.ones(1), {}, np.ones(1, dtype=bool), observed
    )
    adaptive, permission, shell = adaptive_shell(volume, features)
    monkeypatch.setattr(run_geometry_first_v815, "prepare", lambda args: (source, volume, features))
    history, archive = tmp_path / "history", tmp_path / "adaptive"
    history.mkdir()
    archive.mkdir()
    np.savez_compressed(
        history / "material-classes.npz",
        shell=shell,
        reinforcement=permission & ~shell,
        intentional_hollow=adaptive.hollow,
        source_observed=observed,
        permitted_material=solid,
    )
    adaptive_masks = {
        "permission": permission,
        "shell": adaptive.shell,
        "reinforcement": adaptive.reinforcement,
        "cavity": adaptive.hollow,
        "historical_shell": shell,
        "feature_region": features.region_ids,
    }
    adaptive_path = archive / "material-masks.npz"
    np.savez_compressed(adaptive_path, **adaptive_masks)
    _write(tmp_path / "verified-v89-baseline.json", {"headRoiMm": [[0, 0, 0], [16, 16, 6.4]]})
    args = Namespace(history=history, adaptive=archive, output=tmp_path)
    replay = run_geometry_first_v815.demand_for(args)
    assert np.array_equal(replay.permission, permission)
    assert np.array_equal(replay.historical.shell, shell)
    assert np.array_equal(replay.adaptive.reinforcement, adaptive.reinforcement)
    assert replay.head.sum() == 8
    changed = adaptive.reinforcement.copy()
    changed[0, 0, 0] = ~changed[0, 0, 0]
    np.savez_compressed(adaptive_path, **(adaptive_masks | {"reinforcement": changed}))
    with pytest.raises(ValueError, match="V8.12-A mask mismatch: reinforcement"):
        run_geometry_first_v815.demand_for(args)


def test_frozen_relative_head_depth_threshold_is_inclusive():
    frozen = {
        "head": {
            "normalizedDepthPercent": 0.7538654506033301,
            "silhouetteIoU": 0.96,
            "meanCiede2000": 10,
        },
        "full": {
            "normalizedDepthPercent": 1.1730029126657793,
            "silhouetteIoU": 0.90,
            "meanCiede2000": 9,
        },
    }
    threshold = 0.7161721780731636
    summaries = {**frozen, "head": {**frozen["head"], "normalizedDepthPercent": threshold}}
    rays = {scope: {"sourceToLego": {"front": {"meanNormalAngleDegrees": 45}}} for scope in frozen}
    coverage = {
        scope: {name: {"coverage": 0.98} for name in ("shell", "reinforcement")} for scope in frozen
    }
    old = {
        "fidelitySummary": frozen,
        "material": {"historicalCoverage": coverage},
        "recomputedFrozenFidelity": rays,
    }
    assert selection_failures(summaries, rays, coverage, True, old) == []
    summaries["head"]["normalizedDepthPercent"] = np.nextafter(threshold, np.inf)
    assert selection_failures(summaries, rays, coverage, True, old) == ["head normalized depth"]
