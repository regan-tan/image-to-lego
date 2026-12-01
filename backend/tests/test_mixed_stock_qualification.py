"""Independent M6A.1 geometry, scoped contacts and transactional regressions."""

from dataclasses import replace
from pathlib import Path
from time import monotonic

import numpy as np
import pytest

from app.conversion import mixed_stock_qualification as m
from app.conversion import specialised_reconstruction as r
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local
from app.conversion.v83_mechanics import AssemblyIndex
from scripts.run_catalogue_milestone_5a import evidence, fixture, historical_reconstruct, stock
from scripts.run_catalogue_milestone_6a1 import mixed_fixture


@pytest.mark.parametrize("key", sorted(m.HISTORICAL_IDS))
@pytest.mark.parametrize("angle", r.q.QUARTER_TURNS)
def test_authored_face_and_quarter_turns(key: str, angle: int) -> None:
    # Check the literal authored sloped face, independent of the compatibility body.
    path = Path(__file__).resolve().parents[2] / f"part_geometry/ldraw_source/parts/{key}.dat"
    face = next(
        line.split()[2:] for line in path.read_text().splitlines() if line.startswith("4 16 10 20")
    )
    points = np.asarray(face, float).reshape(-1, 3)
    local = np.asarray([ldraw_to_part_local(tuple(p), ldraw_source_frame(key)) for p in points])
    run = 1 if key == "3040b" else 2
    assert set(map(tuple, local)) == {
        (0.0, 0.0, 0.5),
        (0.0, 1.0, 0.5),
        (float(run), 0.0, 3.0),
        (float(run), 1.0, 3.0),
    }
    world = np.concatenate(m.body_prisms_mm(stock(key, x=2, y=3, z=1, angle=angle)))
    # Explicit upright clockwise maps, independently expressed in physical units.
    for x, y, z in local:
        rx, ry = {0: (x, y), 90: (y, run + 1 - x), 180: (run + 1 - x, 1 - y), 270: (1 - y, x)}[
            angle
        ]
        expected = np.asarray((rx + 2, ry + 3, z + 1)) * (8, 8, 3.2)
        assert np.any(np.all(np.isclose(world, expected), axis=1))


@pytest.mark.parametrize("key", sorted(m.HISTORICAL_IDS))
@pytest.mark.parametrize("angle", r.q.QUARTER_TURNS)
def test_real_generated_installation_preserves_historical_stock(key: str, angle: int) -> None:
    index, target = mixed_fixture(key, angle)
    original = tuple(index.placements.values())
    owners, lineage = index.owners.copy(), index.lineage.copy()
    links = {i: v.copy() for i, v in index.links.items()}
    args = (index, iter((((0, 0, 2), False),)), evidence(index, target), 12)
    result = r.reconstruct(*args, admission=r.Admission(frozenset(("54200",))), mixed_stock=True)
    assert result.stop == "single transaction accepted"
    assert original[-1] in result.placements
    assert any(p.brick_type.part_id == "54200" for p in result.placements)
    m.validate_fixture(result.placements)
    assert m.nominal_contact(original[0], original[-1])
    assert tuple(index.placements.values()) == original
    assert np.array_equal(index.owners, owners)
    assert index.links == links and index.lineage == lineage
    for counts in result.funnel().values():
        assert counts["generated"] == counts["final surviving"] + sum(
            v for k, v in counts.items() if k.startswith("failure:")
        )
    default = r.reconstruct(index, iter(()), (), 12, admission=r.Admission(frozenset(("54200",))))
    assert default.stop == "unevaluated retained stock" and default.placements == original


@pytest.mark.parametrize("key", sorted(m.HISTORICAL_IDS))
@pytest.mark.parametrize("angle", r.q.QUARTER_TURNS)
def test_boundary_contact_and_nearby_separation(key: str, angle: int) -> None:
    historical = stock(key, z=1, angle=angle)
    x, y = (1, 0) if angle in (90, 270) else (0, 1)
    assert not m.bodies_overlap(historical, stock("3039", x=x, y=y, z=1, angle=angle))
    assert not m.bodies_overlap(historical, stock("54200", x=2 * x, y=2 * y, z=1, angle=angle))
    assert m.bodies_overlap(historical, stock("3039", z=1, angle=angle))
    # A 0.000001 mm positive intersection at a box corner must not be rounded away.
    body = m.body_prisms_mm(historical)[-1]
    box = r.q.body_prisms_mm(stock("3024"))[0]
    box += body.max(axis=0) - (1e-6, 1e-6, 1e-6)
    assert r.q._prisms_overlap(body, box)
    centers = box.mean(axis=0)
    assert np.any(centers > body.max(axis=0))


@pytest.mark.parametrize("key", sorted(m.HISTORICAL_IDS))
def test_existing_attachments_and_specialised_mating_scope(key: str) -> None:
    length = r.PART_BY_ID[key].length_studs
    base = stock("3023" if length == 2 else "3623")
    slope = stock(key, z=1)
    cap = stock("3024", x=length - 1, z=4)
    m.validate_fixture((base, slope, cap))
    assert m.nominal_contact(base, slope) and m.nominal_contact(slope, cap)
    new = stock("54200", x=length - 1, z=4)
    assert not m.nominal_contact(slope, new)
    with pytest.raises(ValueError, match="clearance"):
        m.validate_fixture((base, slope, new))
    # New-to-historical mating is also prohibited at the exact stud/receiver pair.
    new_lower = stock("3039", z=1)
    old_upper = stock(key, x=1, z=4)
    assert not m.nominal_contact(new_lower, old_upper)
    with pytest.raises(ValueError, match="clearance"):
        m.validate_fixture((stock("3022"), new_lower, old_upper))


def test_complete_trial_retained_collisions_protection_and_dependencies() -> None:
    index, _ = mixed_fixture("3040b")
    baseline = tuple(index.placements.values())
    added = (stock("54200", z=1),)
    retained = (baseline[0], baseline[-1])
    assert (
        r.validate_trial(
            baseline, retained, added, index.allowed, frozenset(), 12, mixed_stock=True
        )[0]
        is None
    )
    protected = frozenset((min(r.q.world_occupancy(added[0], positive_volume=True)),))
    assert (
        r.validate_trial(baseline, retained, added, index.allowed, protected, 12, mixed_stock=True)[
            0
        ]
        == "protected volume"
    )
    forbidden = index.allowed.copy()
    forbidden[0, 0, 1] = False
    assert (
        r.validate_trial(baseline, retained, added, forbidden, frozenset(), 12, mixed_stock=True)[0]
        == "material permission"
    )
    assert (
        r.validate_trial(
            baseline, retained, added, index.allowed, frozenset(), 2, mixed_stock=True
        )[0]
        == "part budget"
    )
    collision = (*retained, stock("3005", x=2, y=1, z=1))
    assert (
        r.validate_trial(
            baseline, collision, added, index.allowed, frozenset(), 12, mixed_stock=True
        )[0]
        == "body collision"
    )
    # Removing a historical owner may leave an independently grounded bridge,
    # but the bridge's lost direct attachment must still reject the transaction.
    base, old = stock("3023"), stock("3040b", z=1)
    side = (stock("3024", x=2), stock("3005", x=2, z=1))
    bridge = stock("3023", x=1, z=4)
    before = (base, old, *side, bridge)
    failure, passed = r.validate_trial(
        before,
        (base, *side, bridge),
        (stock("54200", z=1),),
        np.ones((3, 1, 5), bool),
        frozenset(),
        12,
        mixed_stock=True,
    )
    assert failure == "retained dependency" and "support reachable" in passed


@pytest.mark.parametrize("key", ("11477", "15068", "50950", "41769"))
def test_unknown_or_unreviewed_stock_fails_closed(key: str) -> None:
    with pytest.raises(ValueError):
        m.validate_fixture((stock(key),))
    assert (
        r.validate_trial(
            (), (), (stock(key),), np.ones((8, 8, 5), bool), frozenset(), 12, mixed_stock=True
        )[0]
        == "unevaluated retained stock"
    )


def test_exact_pair_clearance_and_invalid_pose() -> None:
    slope = stock("3039", z=1)
    assert m.nominal_contact(stock("3022"), slope)
    # An exact receiver pair elsewhere cannot ground an unrelated elevated part.
    with pytest.raises(ValueError, match="grounding"):
        m.validate_fixture((stock("3024", x=1, z=1), stock("3040b", z=2)))
    with pytest.raises(ValueError, match="identity or pose"):
        m.body_prisms_mm(replace(stock("3040b"), orientation_degrees=45))


def test_matching_contact_does_not_exempt_another_stud(monkeypatch: pytest.MonkeyPatch) -> None:
    base, slope, cap = stock("3023"), stock("3040b", z=1), stock("3024", x=1, z=4)
    original = m.stud_clearance_boxes_mm

    def extra_unknown_stud(p: r.BrickPlacement):
        boxes = original(p)
        if p == slope:
            stud, box = boxes[0]
            x, y, z = stud.coordinate
            return boxes + ((replace(stud, coordinate=(x, y, z + 0.25)), box),)
        return boxes

    monkeypatch.setattr(m, "stud_clearance_boxes_mm", extra_unknown_stud)
    assert m.nominal_contact(slope, cap)
    with pytest.raises(ValueError, match="clearance"):
        m.validate_fixture((base, slope, cap))
    failure, _ = r.validate_trial(
        (), (), (base, slope, cap), np.ones((3, 1, 5), bool), frozenset(), 12, mixed_stock=True
    )
    assert failure == "stud clearance"


@pytest.mark.parametrize("key", ("3039", "3298"))
def test_historical_owner_replacement_and_partial_removal_guard(key: str) -> None:
    index, target, seed = fixture(key)
    historical_reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        r.DEFAULT_LIMITS.trials,
        monotonic() + r.DEFAULT_LIMITS.seconds,
    )
    before = tuple(index.placements.values())
    assert any(p.brick_type.part_id in m.HISTORICAL_IDS for p in before)
    result = r.reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(r.EXPERIMENTAL_IDS)),
        mixed_stock=True,
    )
    assert result.stop == "single transaction accepted"
    assert any(p.brick_type.part_id == key for p in result.placements)
    assert any(c.failure == "partial historical owner removal" for c in result.candidates)
    assert tuple(index.placements.values()) == before
    m.validate_fixture(result.placements)


def test_unreviewed_existing_specialised_attachment_is_reported_and_not_promoted() -> None:
    # The historical matcher admits this pair, but no new mixed-stock mating
    # claim follows. Even an existing such pair stays blocked in this adapter.
    parts = (stock("3023"), stock("3040b", z=1), stock("3040b", x=1, z=4))
    index = AssemblyIndex.build(parts, np.ones((3, 1, 7), bool), expanded=True)
    result = r.reconstruct(
        index, iter(()), (), 12, admission=r.Admission(frozenset(("54200",))), mixed_stock=True
    )
    assert result.stop.startswith("unverified mixed baseline:")
    assert result.placements == parts and not result.candidates


def test_independent_rejection_restores_every_index_field(monkeypatch: pytest.MonkeyPatch) -> None:
    index, target = mixed_fixture("4286")
    original = tuple(index.placements.values())
    owners, lineage, next_id = index.owners.copy(), index.lineage.copy(), index.next_id
    links = {i: v.copy() for i, v in index.links.items()}
    validate = m.validate_fixture

    def reject(parts: tuple[r.BrickPlacement, ...]) -> None:
        validate(parts)
        if any(p.brick_type.part_id == "54200" for p in parts):
            raise ValueError("independent rejection")

    monkeypatch.setattr(m, "validate_fixture", reject)
    result = r.reconstruct(
        index,
        iter((((0, 0, 2), False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("54200",))),
        mixed_stock=True,
    )
    assert result.placements == original and result.rollbacks
    assert any(
        c.failure == "independent validation: independent rejection" for c in result.candidates
    )
    assert not any("final surviving" in c.stages for c in result.candidates)
    assert np.array_equal(owners, index.owners)
    assert (index.lineage, index.links, index.next_id) == (lineage, links, next_id)


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_original_rectangular_controls_match_default(key: str) -> None:
    for flat in (False, True):
        index, target, seed = fixture(key, flat=flat)
        results = [
            r.reconstruct(
                index,
                iter(((seed, False),)),
                evidence(index, target),
                12,
                admission=r.Admission(frozenset((key,))),
                mixed_stock=mixed,
            )
            for mixed in (False, True)
        ]
        assert results[0].placements == results[1].placements
        assert [c.record() for c in results[0].candidates] == [
            c.record() for c in results[1].candidates
        ]
