"""Source, handedness and independent assembly qualification for the 3 x 2 pair."""

from dataclasses import replace
from hashlib import sha256
from json import loads
from pathlib import Path

import numpy as np
import pytest

from app.conversion import experimental_assembly as a
from app.conversion import specialised_qualification as q
from app.conversion.core import GridPosition
from app.conversion.ldraw_importer import import_part_geometry, referenced_source_files
from app.conversion.mechanical_connectors import resolve_part_mechanical_metadata
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame
from app.conversion.specialised_reconstruction import CANDIDATE_IDS, Admission
from scripts.qualify_catalogue_12c3 import IDS, clearance_sections, fixture, part

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "part_geometry/ldraw_source"


def build(parts, allowed=None, protected=frozenset()):
    if allowed is None:
        allowed = np.ones((8, 8, 10), bool)
    state = a.Assembly.build(parts, allowed, protected, len(parts), a.Work())
    state.audit(len(parts), a.Work())
    return state


@pytest.mark.parametrize("key", IDS)
def test_exact_source_body_studs_and_receiver_clearance(key):
    manifest = loads((ROOT / "part_geometry/milestone-12c3-provenance.json").read_text())["parts"][
        key
    ]
    frame = ldraw_source_frame(key)
    assert frame.ldraw_id == key + "a"
    assert frame.long_axis == "z" and frame.ldraw_origin_in_part_local == (1.5, 1, 1)
    paths = referenced_source_files(SOURCE, frame.ldraw_id + ".dat")
    assert {p.relative_to(SOURCE).as_posix() for p in paths} == set(manifest["files"])
    for path in paths:
        assert (
            sha256(path.read_bytes()).hexdigest()
            == manifest["files"][path.relative_to(SOURCE).as_posix()]["retainedSha256"]
        )
    mesh = import_part_geometry(SOURCE, source_file=frame.ldraw_id + ".dat", source_frame=frame)
    assert sha256(mesh.to_json_bytes()).hexdigest() == manifest["assetSha256"]
    vertices = np.asarray(mesh.positions).reshape(-1, 3)
    body = vertices[vertices[:, 2] <= 1]
    x, y, z = body.T
    assert np.all((x >= 0) & (x <= 3) & (y >= 0) & (y <= 2) & (z >= 0))
    if key == "43722":
        assert np.all(y >= 1 - x / 3 - 1e-9)
    else:
        assert np.all(y <= 1 + x / 3 + 1e-9)
    # The exact top row is the only authored male stud group.
    top = vertices[vertices[:, 2] > 1]
    boxes = [box / q.MM_SCALE for _, box in q.stud_clearance_boxes_mm(part(key, 0, 0, 0))]
    assert len(boxes) == 3
    for vertex in top:
        assert any(
            np.all(vertex >= box.min(0) - 1e-9) and np.all(vertex <= box.max(0) + 1e-9)
            for box in boxes
        )
    assert len(clearance_sections(key)) == 16
    assert not PART_BY_ID[key].fitter_enabled
    assert resolve_part_mechanical_metadata(PART_BY_ID[key]) is None
    assert key not in CANDIDATE_IDS
    with pytest.raises(ValueError, match="explicitly reviewed"):
        Admission(frozenset({key}))


def rotated(x, y, angle):
    return {0: (x, y), 90: (y, 3 - x), 180: (3 - x, 2 - y), 270: (2 - y, x)}[angle]


@pytest.mark.parametrize("key", IDS)
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_grounded_mirrored_support_and_rotation(key, angle):
    parts = fixture(key, angle)
    state = build(parts)
    assert state.grounded == frozenset(range(8)) and len(state.groups) == 1
    assert state.edges == frozenset((i, 4) for i in range(4)) | frozenset(
        (4, i) for i in range(5, 8)
    )
    subject = parts[4]
    shape = a.geometry(subject)
    row = 1.5 if key == "43722" else 0.5
    studs = [rotated(x, row, angle) for x in (0.5, 1.5, 2.5)]
    receivers = studs + [rotated(2.5, 2 - row, angle)]
    assert {c.coordinate for c in shape.receivers} == {(x + 1, y + 1, 1) for x, y in receivers}
    assert {c.coordinate for c, _ in shape.studs} == {(x + 1, y + 1, 2) for x, y in studs}
    local = q.local_occupancy(key, positive_volume=True)
    expected = set()
    for x, y, z in local:
        rx, ry = rotated((x + 0.5) / 4, (y + 0.5) / 4, angle)
        expected.add((round(rx * 4 - 0.5) + 4, round(ry * 4 - 0.5) + 4, z + 4))
    assert shape.coverage == expected
    cache = a.GeometryCache()
    cached = cache.get(subject, a.Work())
    assert cache.get(subject, a.Work()) is cached
    assert cached.coverage == shape.coverage and cached.receivers == shape.receivers
    for actual, reference in zip(cached.bodies, shape.bodies, strict=True):
        np.testing.assert_array_equal(actual, reference)
        assert not actual.flags.writeable


def test_handedness_cannot_be_exchanged_by_rotation():
    right = q.local_occupancy("43722", positive_volume=True)
    left = q.local_occupancy("43723", positive_volume=True)
    assert {(x, 7 - y, z) for x, y, z in right} == left
    assert len(right) == 312 == len(left)
    left_world = q.world_occupancy(part("43723", 0, 0, 0), positive_volume=True)
    for angle in (0, 90, 180, 270):
        assert q.world_occupancy(part("43722", 0, 0, 0, angle), positive_volume=True) != left_world
    # A placement forged with the opposite catalogue record is rejected.
    with pytest.raises(ValueError, match="exact central catalogue"):
        a.geometry(
            replace(part("43722"), brick_type=replace(PART_BY_ID["43722"], ldraw_id="43723a"))
        )


@pytest.mark.parametrize("key", IDS)
def test_adversarial_mechanical_contracts(key):
    subject = part(key)
    parts = fixture(key, 0)
    empty_y = 1 if key == "43722" else 2
    wrong_base = part("3024", 1, empty_y, 0)
    for assembly, reason in (
        ((subject,), "support unreachable"),
        ((wrong_base, subject), "stud clearance"),
        ((part("3024", 2, empty_y, 0), subject), "stud clearance"),
        ((*parts, subject), "body collision"),
        ((replace(subject, color="red"),), "manufactured colour"),
        ((part(key, 7, 1, 1),), "bounds"),
        ((replace(subject, orientation_degrees=45),), "quarter turns"),
        ((replace(subject, position=GridPosition(1.5, 1, 1)),), "integer grid"),
        # Receiver at the wide end has no upper male stud.
        ((parts[3], subject, part("3024", 3, empty_y, 2)), "support unreachable"),
        ((parts[0], subject, part("3070b", 1, 2 if key == "43722" else 1, 2)), "stud clearance"),
    ):
        with pytest.raises(ValueError, match=reason):
            build(assembly)
    shape = a.geometry(subject)
    covered = min(shape.coverage)
    with pytest.raises(ValueError, match="protected volume"):
        build((subject,), protected=frozenset({covered}))
    denied = np.ones((8, 8, 10), bool)
    denied[tuple(v // 4 for v in covered)] = False
    with pytest.raises(ValueError, match="material permission"):
        build((subject,), denied)
    cavity = np.zeros((8, 8, 10), bool)
    cavity[1, 2 if key == "43722" else 1, 0] = True
    historical = a.HistoricalProtection.create(cavity, (), frozenset())
    moved = part(key, z=2)
    with pytest.raises(ValueError, match="protected cavity body volume"):
        a.permissions(
            moved,
            a.geometry(moved),
            np.ones((8, 8, 10), bool),
            frozenset(),
            a.Work(),
            historical=historical,
        )
    stud_cell = (6, 10 if key == "43722" else 6, 8)
    with pytest.raises(ValueError, match="protected stud volume"):
        build((subject,), protected=frozenset({stud_cell}))
    with pytest.raises(ValueError, match="protected cavity stud volume"):
        a.permissions(
            subject, shape, np.ones((8, 8, 10), bool), frozenset(), a.Work(), historical=historical
        )
    # Empty cut-away corner is inside the bounding box but excluded from both
    # conservative body coverage and the actual protected cell.
    empty = (4, 4 if key == "43722" else 11, 4)
    assert empty not in shape.coverage
    build(parts, protected=frozenset({empty}))
    probe = q.QualifiedBody("probe", q.PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 16
    bodies = q.m12c_local_prisms(key)
    assert not any(
        q._prisms_overlap(probe + (0.05, 0.05 if key == "43722" else 1.85, 0), p) for p in bodies
    )
    assert any(
        q._prisms_overlap(probe + (1.5, 0.51 if key == "43722" else 1.45, 0), p) for p in bodies
    )
