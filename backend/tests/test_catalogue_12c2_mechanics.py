"""Independent source and assembly fixtures for the M12C.2 offline contracts."""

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
from app.conversion.part_coordinates import PartLocalFrame, ldraw_source_frame, rotate_part_local
from app.conversion.part_geometry import load_part_geometry
from app.conversion.specialised_reconstruction import CANDIDATE_IDS, Admission
from scripts.qualify_catalogue_12c2 import IDS, fixture, part

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "part_geometry/ldraw_source"


def build(parts, allowed=None, protected=frozenset(), historical=None):
    if allowed is None:
        allowed = np.ones((8, 8, 10), bool)
    state = a.Assembly.build(parts, allowed, protected, len(parts), a.Work(), historical=historical)
    state.audit(len(parts), a.Work())
    return state


@pytest.mark.parametrize("key", IDS)
def test_source_closure_and_authored_envelope(key):
    manifest = loads((ROOT / "part_geometry/milestone-12c2-provenance.json").read_text())["parts"][
        key
    ]
    files = referenced_source_files(SOURCE, key + ".dat")
    assert {p.relative_to(SOURCE).as_posix() for p in files} == set(manifest["files"])
    for path in files:
        assert (
            sha256(path.read_bytes()).hexdigest()
            == manifest["files"][path.relative_to(SOURCE).as_posix()]["retainedSha256"]
        )
    generated = import_part_geometry(
        SOURCE, source_file=key + ".dat", source_frame=ldraw_source_frame(key)
    )
    assert sha256(generated.to_json_bytes()).hexdigest() == manifest["assetSha256"]
    asset = load_part_geometry(key)
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    floor = PART_BY_ID[key].height_plates
    body = vertices[vertices[:, 2] <= floor]
    prisms = q.m12c_local_prisms(key)
    contained = np.zeros(len(body), bool)
    # Independent horizontal convex polygon and vertical slab containment, including
    # the source's decimal vertices along the shared internal facet boundaries.
    for prism in prisms:
        xy = prism[[0, 1, 5, 4], :2]
        edges = np.roll(xy, -1, axis=0) - xy
        offsets = body[:, None, :2] - xy
        cross = edges[:, 0] * offsets[:, :, 1] - edges[:, 1] * offsets[:, :, 0]
        contained |= (
            ((cross >= -1e-9).all(1) | (cross <= 1e-9).all(1))
            & (body[:, 2] >= prism[:, 2].min())
            & (body[:, 2] <= prism[:, 2].max())
        )
    assert contained.all(), body[~contained]
    subject = part(key, 0, 0, 0)
    boxes = [box / q.MM_SCALE for _, box in q.stud_clearance_boxes_mm(subject)]
    for vertex in vertices[vertices[:, 2] > floor]:
        assert any(
            np.all(vertex >= box.min(0) - 1e-9) and np.all(vertex <= box.max(0) + 1e-9)
            for box in boxes
        )
    assert not PART_BY_ID[key].fitter_enabled
    assert resolve_part_mechanical_metadata(PART_BY_ID[key]) is None
    assert key not in CANDIDATE_IDS
    with pytest.raises(ValueError, match="explicitly reviewed"):
        Admission(frozenset({key}))


@pytest.mark.parametrize("key", IDS)
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_grounded_rotations_and_cache(key, angle):
    parts = fixture(key, angle)
    state = build(parts)
    assert len(state.grounded) == len(parts) and len(state.groups) == 1
    subject = next(p for p in parts if p.brick_type.part_id == key)
    shape = a.geometry(subject)
    cache = a.GeometryCache()
    cached = cache.get(subject, a.Work())
    assert cached.receivers == shape.receivers and cached.coverage == shape.coverage
    assert cached is cache.get(subject, a.Work())
    for x, y in zip(cached.bodies, shape.bodies, strict=True):
        np.testing.assert_array_equal(x, y)
        assert not x.flags.writeable
    frame = PartLocalFrame(
        subject.brick_type.length_studs,
        subject.brick_type.width_studs,
        subject.brick_type.height_plates,
    )
    local = (
        [(0.5, 0.5, 0.0)]
        if key != "30357"
        else [(x + 0.5, y + 0.5, 0.0) for x in range(3) for y in range(3) if (x, y) != (2, 2)]
    )
    expected = {tuple(v + 1 for v in rotate_part_local(p, frame, angle)) for p in local}
    assert {c.coordinate for c in shape.receivers} == expected
    expected_studs = (
        {(x, y, z + subject.brick_type.height_plates) for x, y, z in expected}
        if key != "3070b"
        else set()
    )
    assert {c.coordinate for c, _ in shape.studs} == expected_studs
    assert len(shape.coverage) == len(q.local_occupancy(key, positive_volume=True))


@pytest.mark.parametrize("key", IDS)
def test_negative_contracts(key):
    subject = part(key)
    base = part("3024", z=0)
    for assembly, reason in (
        ((subject,), "support unreachable"),
        ((subject, part("3024", 5, 5, 0)), "support unreachable"),
        ((base, subject, subject), "body collision"),
        ((replace(subject, color="red"),), "manufactured colour"),
        ((part(key, 8, 1, 1),), "bounds"),
        (
            (base, subject, part("6141", z=1 + subject.brick_type.height_plates)),
            "support unreachable" if key == "3070b" else "stud clearance",
        ),
    ):
        with pytest.raises(ValueError, match=reason):
            build(assembly)
    with pytest.raises(ValueError, match="quarter turns"):
        build((replace(subject, orientation_degrees=45),))
    with pytest.raises(ValueError, match="integer grid"):
        build((replace(subject, position=GridPosition(1.5, 1, 1)),))
    coverage = a.geometry(subject).coverage
    protected = frozenset({min(coverage)})
    with pytest.raises(ValueError, match="protected volume"):
        build((subject,), protected=protected)
    with pytest.raises(ValueError, match="protected stud volume"):
        build((base,), protected=protected)
    denied = np.ones((8, 8, 10), bool)
    denied[1, 1, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        build((base, subject), denied)
    cavity = np.zeros((8, 8, 10), bool)
    cavity[1, 1, 0] = True
    historical = a.HistoricalProtection.create(cavity, (), frozenset())
    with pytest.raises(ValueError, match="protected cavity body volume"):
        moved = replace(subject, position=GridPosition(1, 1, 2))
        a.permissions(
            moved,
            a.geometry(moved),
            np.ones((8, 8, 10), bool),
            frozenset(),
            a.Work(),
            historical=historical,
        )


def test_tile_top_and_missing_corner_and_collars():
    with pytest.raises(ValueError, match="support unreachable"):
        build((part("3024", z=0), part("3070b"), part("3024", z=2)))
    corner = part("30357")
    shape = a.geometry(corner)
    assert (15, 15, 4) not in shape.coverage
    assert (3.5, 3.5, 1) not in {c.coordinate for c in shape.receivers}
    with pytest.raises(ValueError, match="stud clearance"):
        build((part("3024", 3, 3, 0), corner))
    # A cell completely outside the rim is free even though inside the bounding box.
    build(fixture("30357", 0), protected=frozenset({(15, 15, 4)}))
    cell = q.QualifiedBody("probe", PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 16
    assert not any(q._prisms_overlap(cell + (2.9, 2.9, 0), p) for p in q.m12c_local_prisms("30357"))
    assert any(q._prisms_overlap(cell + (2.3, 2.3, 0), p) for p in q.m12c_local_prisms("30357"))
    for key in ("6141", "3062b"):
        bodies = q.m12c_local_prisms(key)
        assert min(p[:, 0].min() for p in bodies if p[:, 2].min() == 0) == pytest.approx(0.1)
        assert min(p[:, 0].min() for p in bodies if p[:, 2].min() == 0.625) == pytest.approx(0)
        # The inset collar leaves this lateral probe clear at the bottom, but
        # the corresponding probe at the full-diameter stratum collides.
        assert not any(q._prisms_overlap(cell + (0.01, 0.47, 0.1), p) for p in bodies)
        assert any(q._prisms_overlap(cell + (0.01, 0.47, 0.7), p) for p in bodies)
        with pytest.raises(ValueError, match="stud clearance"):
            build((part("3024", z=0), part(key), part("6141", z=1 + PART_BY_ID[key].height_plates)))
