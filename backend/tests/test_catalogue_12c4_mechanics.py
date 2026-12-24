"""Offline mechanical qualification for three terminal finishing tiles."""

from dataclasses import replace
from hashlib import sha256
from itertools import product
from json import loads
from pathlib import Path

import numpy as np
import pytest

from app.conversion import experimental_assembly as a
from app.conversion import specialised_qualification as q
from app.conversion.core import GridPosition
from app.conversion.ldraw_importer import import_part_geometry, referenced_source_files
from app.conversion.mechanical_connectors import (
    matching_vertical_connectors,
    resolve_part_mechanical_metadata,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, visual_offset
from app.conversion.specialised_reconstruction import CANDIDATE_IDS, Admission
from scripts.qualify_catalogue_12c4 import IDS, clearance_sections, fixture, part

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "part_geometry/ldraw_source"


def build(parts, allowed=None, protected=frozenset(), historical=None):
    if allowed is None:
        allowed = np.ones((8, 8, 10), bool)
    state = a.Assembly.build(parts, allowed, protected, len(parts), a.Work(), historical=historical)
    state.audit(len(parts), a.Work())
    return state


@pytest.mark.parametrize("key", IDS)
def test_exact_source_closure_and_studless_body(key):
    manifest = loads((ROOT / "part_geometry/milestone-12c4-provenance.json").read_text())["parts"][
        key
    ]
    frame = ldraw_source_frame(key)
    paths = referenced_source_files(SOURCE, key + ".dat")
    assert {p.relative_to(SOURCE).as_posix() for p in paths} == set(manifest["files"])
    for path in paths:
        assert (
            sha256(path.read_bytes()).hexdigest()
            == manifest["files"][path.relative_to(SOURCE).as_posix()]["retainedSha256"]
        )
    mesh = import_part_geometry(SOURCE, source_file=key + ".dat", source_frame=frame)
    assert sha256(mesh.to_json_bytes()).hexdigest() == manifest["assetSha256"]
    vertices = np.asarray(mesh.positions).reshape(-1, 3) + visual_offset(key)
    assert vertices[:, 2].min() == 0 and vertices[:, 2].max() == 1
    contained = np.zeros(len(vertices), bool)
    for prism in q.m12c_local_prisms(key):
        xy = prism[[0, 1, 5, 4], :2]
        edges = np.roll(xy, -1, axis=0) - xy
        offsets = vertices[:, None, :2] - xy
        cross = edges[:, 0] * offsets[:, :, 1] - edges[:, 1] * offsets[:, :, 0]
        contained |= (
            ((cross >= -1e-9).all(1) | (cross <= 1e-9).all(1))
            & (vertices[:, 2] >= prism[:, 2].min())
            & (vertices[:, 2] <= prism[:, 2].max())
        )
    assert contained.all(), vertices[~contained]
    assert clearance_sections(key)["sections"]
    assert not PART_BY_ID[key].fitter_enabled
    assert resolve_part_mechanical_metadata(PART_BY_ID[key]) is None
    assert key not in CANDIDATE_IDS
    with pytest.raises(ValueError, match="explicitly reviewed"):
        Admission(frozenset({key}))
    assert not q.stud_clearance_boxes_mm(part(key))


def rotated(x, y, width, angle):
    return {0: (x, y), 90: (y, 2 - x), 180: (2 - x, width - y), 270: (width - y, x)}[angle]


@pytest.mark.parametrize("key", IDS)
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_grounded_rotations_and_geometry_cache(key, angle):
    parts = fixture(key, angle)
    state = build(parts)
    count = len(parts) - 1
    assert state.grounded == frozenset(range(len(parts))) and len(state.groups) == 1
    assert state.edges == frozenset((i, count) for i in range(count))
    subject = parts[-1]
    shape = a.geometry(subject)
    width = 1 if key == "3069b" else 2
    local = [(x + 0.5, y + 0.5) for x in range(2) for y in range(width)]
    expected = {rotated(x, y, width, angle) for x, y in local}
    assert {(x + 1, y + 1, 1) for x, y in expected} == {c.coordinate for c in shape.receivers}
    assert not shape.studs
    cache = a.GeometryCache()
    cached = cache.get(subject, a.Work())
    assert cache.get(subject, a.Work()) is cached
    assert cached.receivers == shape.receivers and cached.coverage == shape.coverage
    local_cells = q.local_occupancy(key, positive_volume=True)
    expected_cells = set()
    for x, y, z in local_cells:
        rx, ry = rotated((x + 0.5) / 4, (y + 0.5) / 4, width, angle)
        expected_cells.add((round(rx * 4 - 0.5) + 4, round(ry * 4 - 0.5) + 4, z + 4))
    assert shape.coverage == expected_cells
    for actual, reference in zip(cached.bodies, shape.bodies, strict=True):
        np.testing.assert_array_equal(actual, reference)
        assert not actual.flags.writeable


@pytest.mark.parametrize("key", IDS)
def test_negative_contacts_permissions_and_cavity(key):
    subject = part(key)
    base = part("3024", z=0)
    lower = part("6141")
    for parts, reason in (
        ((subject,), "support unreachable"),
        ((part("3024", 6, 6, 0), subject), "support unreachable"),
        ((base, subject, part("3024", z=2)), "support unreachable"),
        ((base, subject, subject), "body collision"),
        ((base, lower, part(key, z=2)), "stud clearance"),
        ((replace(subject, color="red"),), "manufactured colour"),
        ((part(key, 7, 1, 1),), "bounds"),
        ((replace(subject, orientation_degrees=45),), "quarter turns"),
        ((replace(subject, position=GridPosition(1.5, 1, 1)),), "integer grid"),
    ):
        with pytest.raises(ValueError, match=reason):
            build(parts)
    shape = a.geometry(subject)
    cell = min(shape.coverage)
    with pytest.raises(ValueError, match="protected volume"):
        build((subject,), protected=frozenset({cell}))
    denied = np.ones((8, 8, 10), bool)
    denied[tuple(v // 4 for v in cell)] = False
    with pytest.raises(ValueError, match="material permission"):
        build((subject,), denied)
    with pytest.raises(ValueError, match="protected stud volume"):
        build((base,), protected=frozenset({(6, 6, 4)}))
    # A valid earlier conventional stud owns the exception. A tile replacing
    # or covering that stud still has body material in the historical cavity.
    cavity = np.zeros((8, 8, 10), bool)
    cavity[1, 1, 0] = True
    baseline = (base, part("3024"))
    records = frozenset((1, 0, cell) for cell in product(range(4, 8), range(4, 8), (8, 9)))
    historical = a.HistoricalProtection.create(cavity, baseline, records)
    build(baseline, historical=historical)
    moved = part(key, z=2)
    with pytest.raises(ValueError, match="protected cavity body volume"):
        a.permissions(
            moved,
            a.geometry(moved),
            np.ones((8, 8, 10), bool),
            frozenset(),
            a.Work(),
            owner=1,
            historical=historical,
        )


@pytest.mark.parametrize("key", IDS)
def test_groove_and_unapproved_central_contact(key):
    bodies = q.m12c_local_prisms(key)
    probe = q.QualifiedBody("probe", q.PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 64
    y = 0.5 if key == "3069b" else 1
    assert not any(q._prisms_overlap(probe + (0.01, y, 0.01), p) for p in bodies)
    assert any(q._prisms_overlap(probe + (0.01, y, 0.2), p) for p in bodies)
    shape = a.geometry(part(key))
    conventional = a.geometry(part("3024", z=0)).studs[0][0]
    centre = (2, 1.5 if key == "3069b" else 2, 1)
    hypothetical = replace(conventional, coordinate=centre)
    assert not matching_vertical_connectors((hypothetical,), shape.receivers)


def test_round_corner_and_rim_fringe_and_equivalent_rectangular_turns():
    parts = fixture("14769", 0)
    shape = a.geometry(parts[-1])
    assert (4, 4, 7) not in shape.coverage
    assert len(shape.coverage) == 304
    local = q.local_occupancy("14769", positive_volume=True)
    assert sum(x < 0 or y < 0 or x >= 8 or y >= 8 for x, y, _ in local) == 64
    probe = q.QualifiedBody("probe", q.PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 64
    body = q.m12c_local_prisms("14769")
    assert not any(q._prisms_overlap(probe + (0.01, 0.01, 0.5), p) for p in body)
    assert any(q._prisms_overlap(probe + (0.01, 0.99, 0.5), p) for p in body)
    with pytest.raises(ValueError, match="material permission"):
        build((part("14769", x=0),))
    build(parts, protected=frozenset({(4, 4, 7)}))
    fringe = min(shape.coverage)
    assert fringe[0] == 3
    with pytest.raises(ValueError, match="protected volume"):
        build(parts, protected=frozenset({fringe}))
    assert q.world_occupancy(part("3069b", angle=0), positive_volume=True) == q.world_occupancy(
        part("3069b", angle=180), positive_volume=True
    )
    assert q.world_occupancy(part("3069b", angle=90), positive_volume=True) == q.world_occupancy(
        part("3069b", angle=270), positive_volume=True
    )
