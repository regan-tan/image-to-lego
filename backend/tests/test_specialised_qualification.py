"""Milestone 4A analytic bodies, continuous collisions, contacts and preservation."""

import json
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion import specialised_qualification as q
from app.conversion.buildability import directly_supports
from app.conversion.connector_evidence import (
    CanonicalDirection,
    ConnectorFeatureKind,
    extract_connector_evidence,
)
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.mechanical_connectors import resolve_part_mechanical_metadata
from app.conversion.part_catalogue import ALL_PARTS, FITTER_PARTS, PART_BY_ID
from app.conversion.part_coordinates import (
    LDRAW_SOURCE_FRAME_BY_PART_ID,
    ldraw_source_frame,
    rotate_part_local,
)
from app.conversion.part_geometry import load_part_geometry
from app.conversion.physical_geometry import local_physical_geometry
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts

ROOT = Path(__file__).resolve().parents[2]
BEFORE = json.loads(
    (Path(__file__).parent / "fixtures/catalogue_milestone_4a_before.json").read_text()
)


def placement(key: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle)


def test_all_records_hashes_frames_colours_mechanics_and_eligibility_preserved() -> None:
    historical_ids = {p["part_id"] for p in BEFORE["allParts"]}
    historical = [p for p in ALL_PARTS if p.part_id in historical_ids]
    current = json.loads(json.dumps([asdict(p) for p in historical], default=sorted))
    assert current == BEFORE["allParts"]
    assert len(historical) == 24
    assert [p.part_id for p in FITTER_PARTS] == BEFORE["fitterIds"]
    assert len(FITTER_PARTS) == 15
    for expanded, count in ((False, 15), (True, 18)):
        assert list(eligible_parts(expanded=expanded)) == BEFORE["eligible"][str(expanded)]
        assert len(eligible_parts(expanded=expanded)) == count
    assert (
        json.loads(
            json.dumps({k: asdict(LDRAW_SOURCE_FRAME_BY_PART_ID[k]) for k in BEFORE["frames"]})
        )
        == BEFORE["frames"]
    )
    paths = [ROOT / path for path in BEFORE["hashes"]]
    assert len(paths) == 150
    assert {
        p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths
    } == BEFORE["hashes"]
    for part in historical:
        metadata = resolve_part_mechanical_metadata(part)
        assert (
            json.loads(json.dumps(asdict(metadata) if metadata else None))
            == BEFORE["mechanics"][part.part_id]
        )
        if part.shape != "visual_only":
            geometry = local_physical_geometry(part)
            assert {
                "fingerprint": geometry.fingerprint,
                "microcellCount": len(geometry.occupied_local_microcells),
            } == BEFORE["physical"][part.part_id]


@pytest.mark.parametrize("key", q.QUALIFICATION_PART_IDS)
def test_closed_components_volume_scale_and_source_surface_containment(key: str) -> None:
    body = q.qualified_body(key)
    triangles = q.body_triangles_mm(placement(key))
    total = 0.0
    for component in triangles.reshape(-1, 12, 3, 3):
        mesh = trimesh.Trimesh(
            vertices=component.reshape(-1, 3), faces=np.arange(36).reshape(-1, 3), process=True
        )
        assert mesh.is_watertight
        assert mesh.is_winding_consistent
        assert mesh.volume > 0
        total += mesh.volume
    assert total == pytest.approx(body.volume_mm3)
    visual = load_part_geometry(key)
    assert visual is not None
    for point in np.asarray(visual.positions).reshape(-1, 3):
        if point[2] <= body.frame.height_plates:
            assert body.contains(tuple(point)), point
    vertices = np.asarray(visual.positions).reshape(-1, 3)
    for triangle in vertices[np.asarray(visual.indices).reshape(-1, 3)]:
        for weights in ((1 / 3, 1 / 3, 1 / 3), (0.5, 0.5, 0), (0, 0.5, 0.5), (0.5, 0, 0.5)):
            point = np.asarray(weights) @ triangle
            if point[2] <= body.frame.height_plates:
                assert body.contains(tuple(point)), point
    low, high = q.body_bounds_mm(placement(key))
    assert low == (0, 0, 0)
    assert high == pytest.approx(
        (
            body.frame.length_studs * 8,
            body.frame.width_studs * 8,
            (1.95 if key == "54200" else 3) * 3.2,
        )
    )
    assert body.volume_mm3 < np.prod(np.subtract(high, low))


@pytest.mark.parametrize(
    ("key", "roof", "volume"),
    [
        ("3039", ((0, 0.5), (0.5, 1.75), (1, 3), (2, 3)), 1945.6),
        ("3298", ((0, 0.5), (1, 1.75), (2, 3), (3, 3)), 2662.4),
        (
            "54200",
            ((0, 0.5), (0.8, 1.7), (0.9175, 1.87625), (0.966665, 1.95), (1, 1.95)),
            255.82934592,
        ),
    ],
)
def test_analytic_profiles_and_envelope_volumes(
    key: str, roof: tuple[tuple[float, float], ...], volume: float
) -> None:
    body = q.qualified_body(key)
    assert body.volume_mm3 == pytest.approx(volume)
    for x, z in roof:
        assert body.contains((x, 0.5, z))
        assert not body.contains((x, 0.5, z + 1e-5))
    assert not body.contains((-0.001, 0.5, 0))
    assert not body.contains((0.5, -0.001, 0.1))
    assert not body.contains((0.5, 0.5, -0.001))


def test_curved_facets_and_step_follow_source_instead_of_shorter_curve() -> None:
    body = q.qualified_body("50950")
    x, roof = 3 - 84.8536 * 0.3827 / 20, 3 - 68.2828 * (1 - 0.9239) / 8
    assert body.contains((x, 0.5, roof))
    assert not body.contains((x, 0.5, roof + 0.0001))
    assert not body.contains((2.5, 0.5, 0.999))
    assert body.contains((2.5, 0.5, 1))
    assert body.contains((1.999, 0.5, 0.1))
    assert not body.contains((2.999, 0.5, 3))


@pytest.mark.parametrize("key", q.QUALIFICATION_PART_IDS)
def test_positive_coverage_is_stricter_than_centre_samples(key: str) -> None:
    centres = q.local_occupancy(key, positive_volume=False)
    positive = q.local_occupancy(key, positive_volume=True)
    assert centres < positive
    body = q.qualified_body(key)
    assert len(centres) * 3.2 == pytest.approx(body.volume_mm3, rel=0.04)
    assert len(positive) * 3.2 >= body.volume_mm3
    if key == "50950":
        assert not any(x >= 8 and z < 4 for x, _, z in positive)
    if key == "3039":
        assert (0, 0, 3) in positive - centres


@pytest.mark.parametrize("key", q.QUALIFICATION_PART_IDS)
@pytest.mark.parametrize("angle", q.QUARTER_TURNS)
def test_rotations_use_one_frame(key: str, angle: int) -> None:
    body = q.qualified_body(key)
    pose = placement(key, 2, 3, 4, angle)
    for original, transformed in zip(body.prisms(), q.body_prisms_mm(pose), strict=True):
        for local, world in zip(original, transformed, strict=True):
            x, y, z = local
            length, width = body.frame.length_studs, body.frame.width_studs
            expected = {
                0: (x, y, z),
                90: (y, length - x, z),
                180: (length - x, width - y, z),
                270: (width - y, x, z),
            }[angle]
            assert world == pytest.approx((np.asarray(expected) + (2, 3, 4)) * (8, 8, 3.2))
    for positive in (False, True):
        local = q.local_occupancy(key, positive_volume=positive)
        world = q.world_occupancy(pose, positive_volume=positive)
        assert len(local) == len(world)
        for x, y, z in local:
            length, width = body.frame.length_studs * 4, body.frame.width_studs * 4
            expected = {
                0: (x, y),
                90: (y, length - 1 - x),
                180: (length - 1 - x, width - 1 - y),
                270: (width - 1 - y, x),
            }[angle]
            assert (expected[0] + 8, expected[1] + 12, z + 16) in world
    for local, world in zip(
        q.qualification_connectors(placement(key)), q.qualification_connectors(pose), strict=True
    ):
        x, y, z = rotate_part_local(local.coordinate, body.frame, angle)
        assert world.coordinate == (x + 2, y + 3, z + 4)
        assert world.direction == local.direction


@pytest.mark.parametrize("key", q.QUALIFICATION_PART_IDS)
def test_separation_touching_overlap_retained_stock_and_protection(key: str) -> None:
    width = PART_BY_ID[key].width_studs
    first = placement(key)
    assert not q.bodies_overlap(first, placement(key, y=width + 1))
    assert not q.bodies_overlap(first, placement(key, y=width))
    assert q.bodies_overlap(first, placement("3024"))
    with pytest.raises(ValueError, match="collision"):
        q.validate_fixture((placement("3024"), first))
    with pytest.raises(ValueError, match="Protected"):
        q.validate_fixture((first,), forbidden=(placement("3024"),))
    q.validate_fixture((first,), forbidden=(placement("3024", y=width),))


def test_continuous_intersection_detects_slivers_and_resolves_slope_boundary() -> None:
    prism = q.body_prisms_mm(placement("3024"))[0]
    assert q._prisms_overlap(prism, prism + (8 - 1e-7, 0, 0))
    assert not q._prisms_overlap(prism, prism + (8, 0, 0))
    ramp = q.body_prisms_mm(placement("3039"))[0]
    tiny_box = prism * (0.1, 0.1, 0.1) + (0, 0, 4)
    assert not q._prisms_overlap(ramp, tiny_box)
    assert q._prisms_overlap(ramp, tiny_box - (0, 0, 3))


@pytest.mark.parametrize("key", ("54200", "3039", "3298"))
@pytest.mark.parametrize("angle", q.QUARTER_TURNS)
def test_stock_contact_mating_height_alignment_and_grounding(key: str, angle: int) -> None:
    upper = placement(key, z=1, angle=angle)
    receiver = q.qualification_connectors(upper)[0].coordinate
    stock = placement("3024", int(receiver[0] - 0.5), int(receiver[1] - 0.5))
    assert q.nominal_contact(stock, upper)
    q.validate_fixture((upper, stock))
    assert not q.nominal_contact(stock, replace(upper, position=GridPosition(0, 0, 2)))
    assert not q.nominal_contact(placement("3024", x=10), upper)
    with pytest.raises(ValueError, match="grounding"):
        q.validate_fixture((upper,))
    with pytest.raises(ValueError, match="grounding"):
        q.validate_fixture((placement(key, z=4, angle=angle), placement("3024", z=3)))


@pytest.mark.parametrize("key", ("3039", "3298"))
def test_plateau_top_interfaces_cross_checked_against_source(key: str) -> None:
    lower = placement(key)
    plateau = PART_BY_ID[key].length_studs - 1
    for y in (0, 1):
        assert q.nominal_contact(lower, placement("3024", x=plateau, y=y, z=3))
        q.validate_fixture((lower, placement("3024", x=plateau, y=y, z=3)))
    assert not q.nominal_contact(lower, placement("3024", z=3))
    source = extract_connector_evidence(
        ROOT / "part_geometry/ldraw_source",
        part_id=key,
        source_file=key + ".dat",
        source_frame=ldraw_source_frame(key),
        part_family=PART_BY_ID[key].family,
    )
    male = [r for r in source if r.feature_kind == ConnectorFeatureKind.MALE_STUD]
    assert {r.canonical_coordinate for r in male} == {
        (plateau + 0.5, 0.5, 3),
        (plateau + 0.5, 1.5, 3),
    }
    assert all(r.direction == CanonicalDirection.POSITIVE_Z for r in male)


@pytest.mark.parametrize("key", ("54200", "50950"))
def test_studless_caps_cannot_directly_stack(key: str) -> None:
    assert not any(
        c.direction == CanonicalDirection.POSITIVE_Z
        for c in q.qualification_connectors(placement(key))
    )
    assert not q.nominal_contact(placement(key), placement("3024", z=PART_BY_ID[key].height_plates))
    with pytest.raises(ValueError, match="grounding"):
        q.validate_fixture((placement(key), placement("3024", z=PART_BY_ID[key].height_plates)))


def test_recess_clearance_is_not_a_receiver_claim() -> None:
    curve = placement("50950")
    assert not q.bodies_overlap(curve, placement("3024", x=2))
    assert q.bodies_overlap(curve, placement("3024", x=2, z=1))
    assert q.bodies_overlap(curve, placement("3024", x=1))
    assert not q.nominal_contact(placement("3024", x=2), curve)
    assert not q.nominal_contact(placement("3024"), placement("50950", z=1))


@pytest.mark.parametrize("key", q.QUALIFICATION_PART_IDS)
def test_opt_in_does_not_remove_existing_guards(key: str) -> None:
    q.qualified_body(key)
    with pytest.raises(ValueError, match="no qualified"):
        local_physical_geometry(PART_BY_ID[key])
    assert resolve_part_mechanical_metadata(PART_BY_ID[key]) is None
    assert not directly_supports(placement("3024"), placement(key, z=1))
    with pytest.raises(ValueError):
        AssemblyIndex.build((placement(key),), np.ones((4, 4, 4), dtype=bool), expanded=True)
    with pytest.raises(ValueError, match="quarter"):
        q.body_prisms_mm(placement(key, angle=45))
    with pytest.raises(ValueError, match="quarter"):
        q.qualification_connectors(placement(key, angle=45))
    with pytest.raises(ValueError, match="exact central"):
        q.body_prisms_mm(
            replace(placement(key), brick_type=replace(PART_BY_ID[key], height_plates=9))
        )
    with pytest.raises(ValueError, match="counterpart"):
        q.nominal_contact(placement("4286"), placement(key, z=3))


def test_unknown_or_invalid_configuration_fails_closed() -> None:
    with pytest.raises(ValueError, match="No Milestone"):
        q.qualified_body("unknown")
    with pytest.raises(ValueError, match="non-negative integer"):
        q.body_prisms_mm(placement("3039", z=-1))
    with pytest.raises(ValueError, match="finite"):
        q.qualified_body("3039").contains((float("nan"), 0, 0))
    with pytest.raises(ValueError, match="must contain"):
        q.validate_fixture(())
    assert not q.nominal_contact(placement("3039"), placement("54200", x=1, z=3))


@pytest.mark.parametrize("key", ("54200", "3039", "3298"))
@pytest.mark.parametrize("angle", q.QUARTER_TURNS)
def test_every_receiver_and_reversed_contact_direction(key: str, angle: int) -> None:
    upper = placement(key, z=1, angle=angle)
    for receiver in q.qualification_connectors(upper):
        if receiver.direction != CanonicalDirection.NEGATIVE_Z:
            continue
        x, y, _ = receiver.coordinate
        lower = placement("3024", x=int(x - 0.5), y=int(y - 0.5))
        assert q.nominal_contact(lower, upper)
        assert not q.nominal_contact(upper, lower)
        q.validate_fixture((lower, upper))


def test_protection_includes_studs_and_unreviewed_recess_engagement_fails_closed() -> None:
    with pytest.raises(ValueError, match="Protected stud"):
        q.validate_fixture((placement("3039"),), forbidden=(placement("3024", x=1, z=3),))
    with pytest.raises(ValueError, match="Unverified stud"):
        q.validate_fixture((placement("50950"), placement("3024", x=2)))


@pytest.mark.parametrize("key", q.QUALIFICATION_PART_IDS)
def test_portable_review_pins_variant_provenance_and_scoped_interfaces(key: str) -> None:
    review = json.loads((ROOT / "part_geometry/milestone-4a-qualification.json").read_text())
    record = review["parts"][key]
    for name, digest in record["sourceHashes"].items():
        assert (
            sha256((ROOT / "part_geometry/ldraw_source" / name).read_bytes()).hexdigest() == digest
        )
    assert record["sourceFrame"] == json.loads(json.dumps(asdict(ldraw_source_frame(key))))
    assert record["connectors"] == json.loads(
        json.dumps([asdict(c) for c in q.qualification_connectors(placement(key))])
    )
    assert record["profileFacets"] == [list(f) for f in q.qualified_body(key).facets]
    assert not record["experimentalAdmission"] and not record["productionAdmission"]
    if key == "50950":
        assert record["connectorStatus"] == "unevaluated"
        assert not record["permittedCounterpartPartIds"]
    else:
        expected = [p.part_id for p in FITTER_PARTS if p.shape == "rectangular"]
        assert record["permittedCounterpartPartIds"] == expected
        # Independent manual expansion of LDCad grids; not tube-centre inference.
        from app.conversion.part_coordinates import ldraw_to_part_local

        receiver_points = {
            ldraw_to_part_local(tuple(p), ldraw_source_frame(key))
            for p in record["shadowEntryPlanesLdu"]
        }
        actual = {
            c.coordinate
            for c in q.qualification_connectors(placement(key))
            if c.direction == CanonicalDirection.NEGATIVE_Z
        }
        assert actual == receiver_points
    source = review["independentEvidence"]
    assert source["commit"] == "9b1131fb1991f8c0bfc072325e4e12f6271aba35"
    assert record["shadowRecord"] in source["records"]
    assert len(source["records"][record["shadowRecord"]]["sha256"]) == 64
