"""Independent source, connector and adversarial structural qualification."""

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
from app.conversion.mechanical_connectors import matching_vertical_connectors
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, visual_offset
from app.conversion.part_geometry import load_part_geometry
from app.conversion.specialised_reconstruction import Admission
from scripts.qualify_catalogue_12c5 import (
    IDS,
    blocked_round_plate_review,
    clearance_sections,
    fixture,
    part,
)
from tests.test_catalogue_12c2_mechanics import build

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "part_geometry/ldraw_source"
RECEIVERS = {
    "3063b": ((1.5, 1.5), (0.5, 0.5)),
    "3747b": ((2.5, 0.5), (2.5, 1.5)),
    "98138": ((0.5, 0.5),),
}
STUDS = {
    "3063b": RECEIVERS["3063b"],
    "3747b": tuple((x + 0.5, y + 0.5) for x in range(3) for y in range(2)),
    "98138": (),
}


def contains(prism, points):
    """Independent convex-face halfspaces, including the inverted underside."""
    result = np.ones(len(points), bool)
    centre = prism.mean(axis=0)
    for face in (
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ):
        vertices = prism[list(face)]
        normal = np.cross(vertices[1] - vertices[0], vertices[2] - vertices[0])
        if np.linalg.norm(normal) < 1e-12:
            continue
        normal /= np.linalg.norm(normal)
        if (centre - vertices[0]) @ normal > 0:
            normal = -normal
        result &= (points - vertices[0]) @ normal <= 1e-9
    return result


@pytest.mark.parametrize("key", IDS)
def test_exact_source_envelope_and_independent_receiver_clearance(key):
    evidence = loads((ROOT / "part_geometry/milestone-12c5-provenance.json").read_text())["parts"][
        key
    ]
    paths = referenced_source_files(SOURCE, key + ".dat")
    assert {p.relative_to(SOURCE).as_posix() for p in paths} == set(evidence["files"])
    for path in paths:
        assert (
            sha256(path.read_bytes()).hexdigest()
            == evidence["files"][path.relative_to(SOURCE).as_posix()]["sha256"]
        )
    generated = import_part_geometry(
        SOURCE, source_file=key + ".dat", source_frame=ldraw_source_frame(key)
    )
    assert sha256(generated.to_json_bytes()).hexdigest() == evidence["assetSha256"]
    asset = load_part_geometry(key)
    vertices = np.asarray(asset.positions).reshape(-1, 3) + visual_offset(key)
    height = PART_BY_ID[key].height_plates
    body = vertices[vertices[:, 2] <= height]
    contained = np.zeros(len(body), bool)
    for prism in q.m12c_local_prisms(key):
        contained |= contains(prism, body)
    assert contained.all(), body[~contained]
    boxes = [box / q.MM_SCALE for _, box in q.stud_clearance_boxes_mm(part(key, 0, 0, 0))]
    for vertex in vertices[vertices[:, 2] > height]:
        assert any(
            np.all(vertex >= box.min(0) - 1e-9) and np.all(vertex <= box.max(0) + 1e-9)
            for box in boxes
        )
    clearance_sections(key)
    assert not PART_BY_ID[key].fitter_enabled
    with pytest.raises(ValueError, match="explicitly reviewed"):
        Admission(frozenset({key}))


@pytest.mark.parametrize("key", IDS)
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_independent_connectors_and_grounded_four_turns(key, angle):
    parts = fixture(key, angle)
    state = build(parts)
    base_count = len(RECEIVERS[key])
    assert state.edges == frozenset(
        [(i, base_count) for i in range(base_count)]
        + [(base_count, i) for i in range(base_count + 1, len(parts))]
    )
    assert state.grounded == frozenset(range(len(parts))) and len(state.groups) == 1
    subject = parts[base_count]
    shape = a.geometry(subject)
    length, width = subject.brick_type.length_studs, subject.brick_type.width_studs

    def expected(points, height):
        result = set()
        for x, y in points:
            rx, ry = {
                0: (x, y),
                90: (y, length - x),
                180: (length - x, width - y),
                270: (width - y, x),
            }[angle]
            result.add((rx + 1, ry + 1, height + 1))
        return result

    assert {c.coordinate for c in shape.receivers} == expected(RECEIVERS[key], 0)
    assert {c.coordinate for c, _ in shape.studs} == expected(
        STUDS[key], subject.brick_type.height_plates
    )
    cache = a.GeometryCache()
    cached = cache.get(subject, a.Work())
    assert cached is cache.get(subject, a.Work())
    assert cached.coverage == shape.coverage and cached.receivers == shape.receivers
    expected_coverage = set()
    for x, y, z in q.local_occupancy(key, positive_volume=True):
        px, py = (x + 0.5) / 4, (y + 0.5) / 4
        rx, ry = {
            0: (px, py),
            90: (py, length - px),
            180: (length - px, width - py),
            270: (width - py, px),
        }[angle]
        expected_coverage.add((round(rx * 4 - 0.5) + 4, round(ry * 4 - 0.5) + 4, z + 4))
    assert shape.coverage == expected_coverage
    for actual, reference in zip(cached.bodies, shape.bodies, strict=True):
        np.testing.assert_array_equal(actual, reference)
        assert not actual.flags.writeable


@pytest.mark.parametrize("key", IDS)
def test_negative_assembly_permissions_and_historical_contracts(key):
    parts = fixture(key, 0)
    subject = parts[len(RECEIVERS[key])]
    for poses, reason in (
        ((subject,), "support unreachable"),
        ((part("3024", 6, 6, 0), subject), "support unreachable"),
        ((*parts, subject), "body collision"),
        ((replace(subject, color="red"),), "manufactured colour"),
        ((replace(subject, position=GridPosition(8, 1, 1)),), "bounds"),
        ((replace(subject, orientation_degrees=45),), "quarter turns"),
        ((replace(subject, position=GridPosition(1.5, 1, 1)),), "integer grid"),
        ((part("3024", z=0), part("6141"), part(key, z=2)), "stud clearance|support unreachable"),
    ):
        with pytest.raises(ValueError, match=reason):
            build(poses)
    cell = max(a.geometry(subject).coverage)
    with pytest.raises(ValueError, match="protected volume"):
        build((subject,), protected=frozenset({cell}))
    allowed = np.ones((8, 8, 10), bool)
    allowed[tuple(v // 4 for v in cell)] = False
    with pytest.raises(ValueError, match="material permission"):
        build(parts, allowed)
    with pytest.raises(ValueError, match="protected stud volume"):
        build((part("3024", z=0),), protected=frozenset({(6, 6, 4)}))
    # Exceptions belong to the recorded owner and exact historical stud, never
    # to a new structural body's material in that same protected space.
    cavity = np.zeros((8, 8, 10), bool)
    cavity[1, 1, 0] = True
    baseline = (part("3024", z=0), part("3024"))
    records = frozenset((1, 0, c) for c in product(range(4, 8), range(4, 8), (8, 9)))
    historical = a.HistoricalProtection.create(cavity, baseline, records)
    build(baseline, historical=historical)
    # Translate a real occupied cell of each partial body into the protected stud.
    moved = replace(subject, position=GridPosition(subject.position.x, subject.position.y, 2))
    protected_cavity = np.zeros((8, 8, 10), bool)
    cx, cy, cz = max(a.geometry(moved).coverage)
    protected_cavity[cx // 4, cy // 4, cz // 4 - 2] = True
    history = a.HistoricalProtection.create(protected_cavity, (), frozenset())
    with pytest.raises(ValueError, match="protected cavity body volume"):
        a.permissions(
            moved,
            a.geometry(moved),
            np.ones((8, 8, 10), bool),
            frozenset(),
            a.Work(),
            owner=1,
            historical=history,
        )


def test_notch_and_inverted_underside_clearance_and_interference():
    probe = (
        q.QualifiedBody("probe", q.PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 128
    )
    corner = q.m12c_local_prisms("3063b")
    # R~39 LDU, 45 degrees: actual basal notch, filled again above Y=20.
    point = (1.38, 0.62, 0.1)
    assert not any(q._prisms_overlap(probe + point, p) for p in corner)
    assert any(q._prisms_overlap(probe + (1.38, 0.62, 0.6), p) for p in corner)
    assert not any(q._prisms_overlap(probe + (0.1, 1.8, 1), p) for p in corner)
    assert any(q._prisms_overlap(probe + (1.8, 1.8, 1), p) for p in corner)
    inverted = q.m12c_local_prisms("3747b")
    assert not any(q._prisms_overlap(probe + (0.5, 0.5, 0.5), p) for p in inverted)
    assert any(q._prisms_overlap(probe + (0.5, 0.5, 2.5), p) for p in inverted)
    assert any(q._prisms_overlap(probe + (2.5, 0.5, 0.1), p) for p in inverted)
    for key, coordinate in (("3063b", (1.5, 0.5, 0)), ("3747b", (0.5, 0.5, 0))):
        connector = a.geometry(part("3024", 0, 0, 0)).studs[0][0]
        assert not matching_vertical_connectors(
            (replace(connector, coordinate=coordinate),), a.geometry(part(key, 0, 0, 0)).receivers
        )
    with pytest.raises(ValueError, match="support unreachable"):
        build((*fixture("98138", 0), part("3024", z=2)))


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_rotated_shape_clearance_and_interference(angle):
    probe = (
        q.QualifiedBody("probe", q.PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 128
    )
    cases = {
        "3063b": (
            ((1.38, 0.62, 0.1), False),
            ((1.38, 0.62, 0.6), True),
            ((0.1, 1.8, 1), False),
            ((1.8, 1.8, 1), True),
        ),
        "3747b": (((0.5, 0.5, 0.5), False), ((0.5, 0.5, 2.5), True), ((2.5, 0.5, 0.1), True)),
        "98138": (
            ((0.01, 0.49, 0.01), False),
            ((0.01, 0.49, 0.2), True),
            ((0.01, 0.01, 0.5), False),
        ),
    }
    for key, points in cases.items():
        record = PART_BY_ID[key]
        length, width = record.length_studs, record.width_studs
        bodies = q.body_prisms_mm(part(key, 0, 0, 0, angle))
        for point, collision in points:
            rotated = []
            for x, y, z in probe + point:
                rx, ry = {
                    0: (x, y),
                    90: (y, length - x),
                    180: (length - x, width - y),
                    270: (width - y, x),
                }[angle]
                rotated.append((rx, ry, z))
            assert (
                any(q._prisms_overlap(np.asarray(rotated) * q.MM_SCALE, p) for p in bodies)
                is collision
            )


def test_60474_and_3941_remain_outside_explicit_assembly():
    assert "60474" not in a.REVIEWED_IDS and "3941" not in a.REVIEWED_IDS
    assert not PART_BY_ID["3941"].verified_color_ids
    assert "15573" not in PART_BY_ID


def test_60474_exact_receiver_and_central_snap_blockers():
    review = blocked_round_plate_review()
    apothem = review["conventionalStudApothemLdu"]
    centres = review["sourceXZLdu"]
    for section in review["sections"]:
        for centre, distance in zip(centres, section["distancesLdu"], strict=True):
            if max(map(abs, centre)) == 30:
                # A wall inside the stud's inscribed circle proves nominal
                # interference regardless of facet orientation.
                assert 0 < apothem - distance < 0.001
            else:
                assert distance > apothem
    fringe = np.asarray(review["centralSnapBelowBaseVerticesLdu"])
    assert 0 < review["centralSnapOverrunLdu"] < 0.001
    for x, z in product((-10, 10), repeat=2):
        assert np.any(
            (fringe[:, 0] > x - 10)
            & (fringe[:, 0] < x + 10)
            & (fringe[:, 2] > z - 10)
            & (fringe[:, 2] < z + 10)
        )
    with pytest.raises(ValueError, match="unevaluated retained stock"):
        build((part("60474"),))


def test_98138_exact_inherited_receiver_evidence_and_studless_roof():
    evidence = loads((ROOT / "part_geometry/milestone-12c5-provenance.json").read_text())
    snap = next(
        r["text"] for n, r in evidence["independentShadow"].items() if n.endswith("/p/stud4o.dat")
    )
    assert "[gender=F]" in snap and "[secs=R 6 4]" in snap and "[scale=YOnly]" in snap
    subpart = (SOURCE / "parts/s/98138s02.dat").read_text()
    assert "0 4 0 1 0 0 0 -1 0 0 0 1 stud4o.dat" in subpart
    assert not a.geometry(part("98138")).studs


@pytest.mark.parametrize("key", ("3063b", "3747b"))
def test_new_stud_material_denial_and_historical_exception_nontransfer(key):
    subject = part(key)
    shape = a.geometry(subject)
    stud, box = shape.studs[0]
    low = np.floor(box.min(0) / q.MM_SCALE * 4).astype(int)
    high = np.ceil(box.max(0) / q.MM_SCALE * 4).astype(int)
    cells = set(product(*(range(lo, hi) for lo, hi in zip(low, high, strict=True))))
    cell = min(cells)
    allowed = np.ones((8, 8, 10), bool)
    allowed[tuple(v // 4 for v in cell)] = False
    with pytest.raises(ValueError, match="stud material permission"):
        a.permissions(subject, shape, allowed, frozenset(), a.Work())
    cavity = np.zeros((8, 8, 10), bool)
    cx, cy, cz = cell
    cavity[cx // 4, cy // 4, cz // 4 - 2] = True
    # Record every exact stud membership intersecting this protected grid cell.
    records = frozenset(
        (0, index, c)
        for index, (_, b) in enumerate(shape.studs)
        for c in product(
            *(
                range(int(lo), int(hi))
                for lo, hi in zip(
                    np.floor(b.min(0) / q.MM_SCALE * 4),
                    np.ceil(b.max(0) / q.MM_SCALE * 4),
                    strict=True,
                )
            )
        )
        if tuple(v // 4 for v in c) == (cx // 4, cy // 4, cz // 4)
    )
    history = a.HistoricalProtection.create(cavity, (subject,), records)
    a.permissions(
        subject,
        shape,
        np.ones((8, 8, 10), bool),
        frozenset(),
        a.Work(),
        owner=0,
        historical=history,
    )
    with pytest.raises(ValueError, match="protected cavity stud volume"):
        a.permissions(
            subject,
            shape,
            np.ones((8, 8, 10), bool),
            frozenset(),
            a.Work(),
            owner=1,
            historical=history,
        )
