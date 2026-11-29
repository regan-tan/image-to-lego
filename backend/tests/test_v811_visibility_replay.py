"""Continuous geometry and replay regressions with offline fixtures."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
from trimesh.creation import annulus, box

from app.conversion.v8_visuals import Camera
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v87_refinement import RepairMasks, _placement
from app.conversion.v88_fixture import Box
from app.conversion.v88_regional import Option, _offset_options
from app.conversion.v89_experiment import Study
from app.conversion.v89_fixtures import local_fixtures
from app.conversion.v810_reconstruction import candidate_record, constraints
from app.conversion.v810_surface import Region, SurfaceWindow, bounds
from app.conversion.v811_replay import (
    body_clips,
    independent_checks,
    option_from_archive,
    profile_clips,
)
from app.conversion.v811_visibility import Limits, Visibility, permission
from scripts.run_geometry_first_v811 import count_arms, fresh_regions, overlap, qualifies
from scripts.v811_fixtures import calibration


def test_first_hits_distinguish_exterior_behind_and_unknown() -> None:
    mesh = box(extents=(60, 60, 20))
    source = Visibility(np.asarray(mesh.vertices), np.asarray(mesh.faces))
    neighborhood = source.neighborhood(np.array(((-4, -4, -4), (35, 35, 14))))
    exterior = neighborhood.observe(np.array((0, 0, 13)))
    interior = neighborhood.observe(np.zeros(3))
    miss = neighborhood.observe(np.array((34, 34, 13)))
    assert exterior[-1].state == "before first surface"
    assert exterior[-1].crossings == 2
    assert interior[-1].state == "behind first surface"
    assert all(hit.state == "unobserved no hit" for hit in miss)


def test_conflicting_coincident_crossing_is_ambiguous() -> None:
    vertices = np.array(((-20, -20, 0), (20, -20, 0), (0, 20, 0)))
    source = Visibility(vertices, np.array(((0, 1, 2), (0, 2, 1))))
    local = source.neighborhood(np.array(((-2, -2, -1), (2, 2, 1))))
    assert local.observe(np.zeros(3))[-1].state == "ambiguous crossing"
    assert local.planar_patch(np.array(((-2, -2, -1), (2, 2, 1)))) is None


def test_calibration_preserves_openings_and_has_known_exterior_volume() -> None:
    report = calibration()
    assert report["validated"]
    assert report["tolerances"]["0.8"]["falsePermissions"] == 0
    assert report["tolerances"]["0.8"]["preservedKnownOpenings"]
    rows = {entry["fixture"]: entry for entry in report["fixtures"]}
    assert rows["open but locally observed"]["results"]["0.8"]["passed"]
    assert not rows["thin sheet"]["boundedPatch"]
    assert not rows["unlabelled aperture"]["boundedPatch"]
    assert rows["sloped crossing"]["results"]["0.8"]["exteriorVolumeMm3"] == pytest.approx(0.16)
    assert local_fixtures()["passed"]


def test_independent_approximation_volume_and_protection_limits() -> None:
    patch = (np.zeros(3), np.array((0, 0, 1.0)))
    body = np.array(((-4, -4, -2.4), (4, 4, 0.4)))
    arguments = {"excess_rays": 0, "limits": Limits()}
    accepted = permission(patch, body, protected=False, **arguments)
    assert accepted[0] == "bounded planar approximation"
    assert accepted[1:] == pytest.approx((0.4, 25.6))
    assert permission(patch, body, protected=True, **arguments)[0] == "protected space"
    assert permission(patch, body, protected=False, spent_region_mm3=24, **arguments)[0] == (
        "approximation budget"
    )
    assert permission(patch, body, protected=False, spent_total_mm3=80, **arguments)[0] == (
        "approximation budget"
    )


def test_depth_gain_from_filling_a_visible_aperture_cannot_authorize_it() -> None:
    ring = np.asarray(annulus(r_min=3, r_max=10, height=2).triangles)
    rear_surface = np.asarray(box(extents=(4, 4, 1)).triangles) - (0, 0, 4)
    filler = rear_surface + (0, 0, 1)
    camera = Camera(np.zeros(3), np.eye(3), 2, 25, None, None)
    window = SurfaceWindow.build(camera, np.concatenate((ring, rear_surface)))
    baseline, _ = window.measure(ring)
    proposal, _ = window.measure(np.concatenate((ring, filler)))
    assert proposal["frozenCameraDepthLossMmRays"] < baseline["frozenCameraDepthLossMmRays"]
    assert proposal["excessRays"] == baseline["excessRays"] == 0
    body = np.stack((filler.min(axis=(0, 1)), filler.max(axis=(0, 1))))
    patch = (np.array((0, 0, -3.5)), np.array((0, 0, 1)))
    assert permission(patch, body, protected=True, excess_rays=0, limits=Limits())[0] == (
        "protected space"
    )
    assert permission(None, body, protected=False, excess_rays=0, limits=Limits())[0] == (
        "unresolved source patch"
    )


def test_exact_body_intersection_and_face_contact() -> None:
    mask = np.ones((3, 3, 3), dtype=bool)
    mask[1, 1, 2] = False
    body = Box((10, 20, 16), (30, 40, 24))
    clips = body_clips([body], mask)
    assert [c for c, _ in clips] == [(1, 1, 2)]
    assert np.prod(clips[0][1][1] - clips[0][1][0]) == pytest.approx(102.4)
    assert not body_clips([Box((0, 20, 16), (20, 40, 24))], mask)


def test_sloped_nominal_body_clips_volume_in_both_upright_directions() -> None:
    allowed = np.ones((5, 5, 6), dtype=bool)
    for angle, x in ((0, 1), (180, 2)):
        blocked = allowed.copy()
        blocked[x, 1, 1] = False
        clips = profile_clips(_placement("3040b", (1, 1, 1), angle), blocked)
        assert [cell for cell, _, _ in clips] == [(x, 1, 1)]
        assert clips[0][2] == pytest.approx(194.56)


def test_replay_keeps_poses_and_exposes_independent_grounding_without_mutation() -> None:
    allowed = np.ones((5, 5, 8), dtype=bool)
    ground = _placement("3023", (1, 1, 0))
    allowed[1, 1, 3] = False
    index = AssemblyIndex.build((ground,), allowed, expanded=True)
    empty = np.zeros_like(allowed)
    study = Study(
        None,  # type: ignore[arg-type]  # The read-only replay does not use source evidence.
        (ground,),
        (),
        index,
        RepairMasks(empty, empty, empty, empty, index.owners >= 0),
        ~allowed,
        {},
        {},
        None,  # type: ignore[arg-type]
        None,  # type: ignore[arg-type]
        np.zeros((2, 3)),
        20,
        1000,
    )
    option = Option(
        "replay",
        frozenset(),
        (_placement("3023", (1, 1, 3)),),
        _offset_options((2, 1, 5))[0].offset,
    )
    archived = json.loads(json.dumps(candidate_record(study, option)))
    replayed = option_from_archive(study, archived)
    assert json.loads(json.dumps(candidate_record(study, replayed))) == archived
    before = index.owners.copy()
    strict = constraints(study, option)
    assert strict["legacyTransactionRejection"] == "protected space"
    check = independent_checks(study, replayed, strict)
    assert check["graphTransactionRejection"] == "lost direct support"
    assert not check["nominalMechanicalPass"]
    assert index.allowed is allowed and not index.allowed[1, 1, 3]
    np.testing.assert_array_equal(index.owners, before)


def test_material_pass_and_good_depth_alone_cannot_advance_checkpoint() -> None:
    row = {
        "A": False,
        "B": False,
        "C": True,
        "D": True,
        "nominalMechanicalPass": False,
        "admitted": False,
        "relativeDepthGain": 0.5,
        "ciede2000Change": 0.0,
    }
    assert count_arms([row])["composedPass"] == 0
    assert not qualifies(row)
    assert not qualifies(dict(row, admitted=True, ciede2000Change=10))
    assert not overlap(np.array(((0, 0, 0), (5, 5, 5))), np.array(((5, 0, 0), (9, 9, 9))))
    assert overlap(np.array(((0, 0, 0), (5, 5, 5))), np.array(((4, 0, 0), (9, 9, 9))))


def test_fresh_selection_excludes_previous_search_neighborhoods() -> None:
    shape = (32, 32, 20)
    views = {}
    for name, center in (("first", (64, 64, 15)), ("second", (144, 144, 15))):
        views[name] = SimpleNamespace(
            camera=Camera(np.asarray(center), np.eye(3), 1, 64, None, None),
            source=SimpleNamespace(face=np.zeros((64, 64)), depth=np.zeros((64, 64))),
        )
    study = SimpleNamespace(
        index=SimpleNamespace(allowed=np.ones(shape, dtype=bool)),
        head=SimpleNamespace(views=views),
    )
    old = Region("historical", "", "first", (12, 12), (5, 10, 4), False, ())
    selected = fresh_regions(study, [old], [[7, 10, 4]])
    assert selected == fresh_regions(study, [old], [[7, 10, 4]])
    assert selected and all(r.cohort == "fresh" for r in selected)
    assert all(not overlap(bounds(r, shape), bounds(old, shape)) for r in selected)
