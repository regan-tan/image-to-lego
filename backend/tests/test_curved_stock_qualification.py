"""M6A.C source-derived geometry and independent transactional controls."""

import json
from dataclasses import replace
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np
import pytest

from app.conversion import experimental_assembly as a
from app.conversion import iterative_reconstruction as r
from app.conversion import mixed_stock_qualification as m
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as old
from app.conversion.core import GridPosition
from app.conversion.mechanical_connectors import MechanicalInterfaceKind as Kind
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local
from app.conversion.part_geometry import load_part_geometry
from app.conversion.physical_geometry import _contains_local_body
from scripts.run_catalogue_milestone_5a import evidence, stock
from scripts.run_catalogue_milestone_6ac import fixture

ROOT = Path(__file__).resolve().parents[2]


def test_reviewed_source_pins_and_independent_receiver_entry_match_canonical_frame():
    review = json.loads((ROOT / "part_geometry/milestone-6ac-qualification.json").read_text())
    for record in review["parts"].values():
        for path, digest in record["sha256"].items():
            assert sha256((ROOT / path).read_bytes()).hexdigest() == digest
    reviewed = review["parts"]["11477"]
    mapped = [
        ldraw_to_part_local(tuple(p), ldraw_source_frame("11477"))
        for p in reviewed["evidenceReceiverEntryLdu"]
    ]
    assert mapped == [c.coordinate for c in m.qualification_connectors(stock("11477"))]


def test_body_contains_authored_vertices_and_face_interiors_without_idealising_curve():
    asset = load_part_geometry("11477")
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    triangles = vertices[np.asarray(asset.indices).reshape(-1, 3)]
    body = m.curved_body()
    # Source decimal roundoff, not a geometrical clearance allowance.
    assert all(body.contains(tuple(p)) for p in vertices)
    for weights in ((1 / 3, 1 / 3, 1 / 3), (0.1, 0.2, 0.7), (0.7, 0.2, 0.1)):
        points = (
            triangles[:, 0]
            + weights[1] * (triangles[:, 1] - triangles[:, 0])
            + weights[2] * (triangles[:, 2] - triangles[:, 0])
        )
        assert all(body.contains(tuple(p)) for p in points)
    assert body.contains((0.5, 0.5, 0.0))
    assert not body.contains((1.5, 0.5, 0.99))
    assert body.contains((1.5, 0.5, 1.0))
    assert body.facets[-1][3] > 2  # Preserve the authored overshoot, never clip it.
    assert not body.contains((0.1, 0.5, 1.5))


@pytest.mark.parametrize("angle", q.QUARTER_TURNS)
def test_literal_decimal_roof_and_all_upright_transforms(angle):
    source = ROOT / "part_geometry/ldraw_source/p/48/1-8cyli.dat"
    face = next(
        line.split()[2:]
        for line in source.read_text().splitlines()
        if line.startswith("4 16 0.9914 1")
    )
    primitive = np.asarray(face, float).reshape(-1, 3)
    # Literal transform from parts/11477.dat, independent of the body builder.
    raw = primitive @ np.asarray(((0, -28.9719, -40), (-20, 0, 0), (0, -28.9719, 40))) + (
        10,
        24.972,
        20,
    )
    points = [ldraw_to_part_local(tuple(p), ldraw_source_frame("11477")) for p in raw]
    placement = stock("11477", x=2, y=3, z=1, angle=angle)
    world = np.concatenate(m.body_prisms_mm(placement))
    for x, y, z in points:
        rx, ry = {0: (x, y), 90: (y, 2 - x), 180: (2 - x, 1 - y), 270: (1 - y, x)}[angle]
        expected = (
            np.asarray((rx + 2, ry + 3, max(0.5, z) + 1 + q.CURVE_ROOF_PAD_PLATES)) * q.MM_SCALE
        )
        assert np.any(np.all(np.isclose(world, expected, rtol=0, atol=1e-12), axis=1))
    cached = a.GeometryCache().get(placement, a.Work())
    assert all(
        np.array_equal(x, y)
        for x, y in zip(cached.bodies, m.body_prisms_mm(placement), strict=True)
    )
    assert np.array_equal(cached.triangles, old.placement_triangles(placement))
    assert not cached.studs
    assert len(cached.receivers) == 1
    assert cached.positive_volume < cached.coverage
    assert cached.positive_volume == a.geometry(placement).positive_volume
    assert cached.coverage == a.geometry(placement).coverage


def test_centre_and_positive_volume_cells_include_roof_fringe():
    p = stock("11477")
    shape = a.geometry(p)
    unit = q.body_prisms_mm(stock("3024"))[0] / 4
    expected = frozenset(
        cell
        for cell in product(range(8), range(4), range(9))
        if any(
            q._prisms_overlap(unit + np.asarray(cell) * q.MM_SCALE / 4, body)
            for body in shape.bodies
        )
    )
    assert expected == shape.positive_volume
    centres = frozenset(
        cell for cell in expected if m.curved_body().contains(tuple((np.asarray(cell) + 0.5) / 4))
    )
    assert centres < expected
    assert any(z == 8 for _, _, z in expected)
    assert not any(z == 8 for _, _, z in centres)
    assert expected <= m.curved_permission_cells(p)


@pytest.mark.parametrize("angle", q.QUARTER_TURNS)
def test_contacts_clearance_touching_and_subcell_intersection(angle):
    curve = stock("11477", z=1, angle=angle)
    receiver = m.qualification_connectors(curve)[0]
    x, y, _ = receiver.coordinate
    base = stock("3024", x=int(x - 0.5), y=int(y - 0.5))
    assert receiver.interface_kind == Kind.STUD_RECEIVER
    assert m.nominal_contact(base, curve)
    m.validate_fixture((base, curve))
    assert not m.nominal_contact(base, replace(curve, position=GridPosition(0, 0, 2)))
    # Shift beyond the whole footprint: touching is not collision or support.
    dx, dy = (0, 1) if angle in (0, 180) else (1, 0)
    neighbour = stock("11477", x=dx, y=dy, z=1, angle=angle)
    assert not m.bodies_overlap(curve, neighbour)
    assert not m.nominal_contact(curve, neighbour)
    body = m.body_prisms_mm(curve)[-1]
    box = q.body_prisms_mm(stock("3024"))[0]
    # Put a tiny box across an actual top vertex; occupancy centres cannot see it.
    corner = body[2]
    box = box * 1e-8 + corner - (1e-9, 1e-9, 1e-9)
    assert a.prisms_overlap(body, box) == q._prisms_overlap(body, box)
    assert q._prisms_overlap(body, box)


def test_exact_receiver_exemptions_and_specialised_mating_remain_blocked():
    base, curve = stock("3024"), stock("11477", z=1)
    m.validate_fixture((base, curve))
    # Wrong grid location cannot borrow the low-row exemption; raised row stays closed.
    assert not m.nominal_contact(stock("3024", x=1), curve)
    with pytest.raises(ValueError, match="clearance|grounding"):
        m.validate_fixture((stock("3024", x=1, z=1), curve))
    lower = stock("3039", z=1)
    upper = stock("11477", x=1, z=4)
    assert not m.nominal_contact(lower, upper)
    with pytest.raises(ValueError, match="clearance"):
        m.validate_fixture((stock("3022"), lower, upper))
    with pytest.raises(ValueError, match="grounding"):
        m.validate_fixture((base, curve, stock("3024", z=3)))


def test_15068_source_is_y_directed_and_general_x_proxy_is_not_promoted():
    vertices = np.asarray(load_part_geometry("15068").positions).reshape(-1, 3)
    # Square footprint does not make these directions interchangeable.
    assert vertices[vertices[:, 1] == 0, 2].max() == 0.5
    assert vertices[vertices[:, 1] == 2, 2].max() > 2
    part = stock("15068").brick_type
    assert _contains_local_body(part, (1.9, 0.1, 1.5))
    assert not _contains_local_body(part, (0.1, 1.9, 1.5))
    for angle in q.QUARTER_TURNS:
        with pytest.raises(ValueError, match="unevaluated"):
            a.geometry(stock("15068", angle=angle))


def test_50950_raised_empty_space_is_not_receiver_qualification():
    curve = stock("50950", z=1)
    assert not q.bodies_overlap(stock("3024", x=2), curve)
    assert not q.qualification_connectors(curve)
    assert not q.nominal_contact(stock("3024", x=2), curve)
    body = q.qualified_body("50950")
    assert not body.contains((2.5, 0.5, 0.99))
    assert body.contains((2.5, 0.5, 1.0))
    assert not q.nominal_contact(stock("3024", x=2, z=1), curve)
    with pytest.raises(ValueError, match="unevaluated"):
        a.geometry(curve)
    with pytest.raises(ValueError):
        old.Admission(frozenset(("50950",)))


@pytest.mark.parametrize("angle", q.QUARTER_TURNS)
def test_original_exhaustive_incremental_and_rebuilt_oracles_with_retained_curve(angle):
    parts = (stock("3020"), stock("11477", x=2, z=1, angle=angle))
    allowed = np.ones((6, 4, 6), bool)
    state = a.Assembly.build(parts, allowed, frozenset(), 20, a.Work())
    for key in old.EXPERIMENTAL_IDS:
        for x, y, z in ((0, 0, 1), (2, 0, 1), (0, 0, 2), (4, 0, 1)):
            added = (stock(key, x=x, y=y, z=z),)
            exhaustive = old.validate_trial(
                parts, parts, added, allowed, frozenset(), 20, mixed_stock=True
            )[0]
            try:
                prospective = state.propose(set(), added, 20, a.Work(), independent=False)
            except ValueError:
                incremental = False
            else:
                incremental = True
                prospective.audit(20, a.Work())
                m.validate_fixture(tuple(prospective.placements.values()))
            try:
                a.Assembly.build(parts + added, allowed, frozenset(), 20, a.Work())
            except ValueError:
                rebuilt = False
            else:
                rebuilt = True
            assert incremental == (exhaustive is None), (angle, added, exhaustive)
            assert rebuilt == incremental, (angle, added, exhaustive)


def test_material_protected_body_and_decimal_fringe_fail_closed():
    parts = (stock("3023"), stock("11477", z=1))
    allowed = np.ones((3, 2, 5), bool)
    for cell in ((0, 0, 4), (7, 0, 12)):
        with pytest.raises(ValueError, match="protected"):
            a.Assembly.build(parts, allowed, frozenset((cell,)), 20, a.Work())
    allowed[1, 0, 3] = False
    with pytest.raises(ValueError, match="material"):
        a.Assembly.build(parts, allowed, frozenset(), 20, a.Work())
    with pytest.raises(ValueError, match="identity or pose"):
        m.body_prisms_mm(replace(parts[-1], orientation_degrees=45))
    with pytest.raises(ValueError, match="identity or pose"):
        m.body_prisms_mm(replace(parts[-1], position=GridPosition(0.5, 0, 1)))
    # Nominal height fits, but its authored positive-volume roof fringe does not.
    with pytest.raises(ValueError, match="bounds"):
        a.Assembly.build((stock("11477"),), np.ones((2, 1, 2), bool), frozenset(), 20, a.Work())


def test_curved_owner_removal_and_lost_support_are_atomic():
    parts = (stock("3023"), stock("11477", z=1))
    state = a.Assembly.build(parts, np.ones((4, 2, 6), bool), frozenset(), 20, a.Work())
    saved = (
        dict(state.placements),
        dict(state.spatial.bins),
        dict(state.cache.entries),
        state.edges,
        state.next_id,
        state.lineage,
    )
    with pytest.raises(ValueError, match="curved historical owner removal"):
        state.propose({1}, (stock("3039", z=1),), 20, a.Work())
    assert saved == (
        dict(state.placements),
        dict(state.spatial.bins),
        dict(state.cache.entries),
        state.edges,
        state.next_id,
        state.lineage,
    )
    with pytest.raises(ValueError, match="support"):
        state.propose(set(), (stock("3024", z=3),), 20, a.Work())


def test_protected_support_stud_and_nonlocal_dependency_with_retained_curve():
    parts = (
        stock("3020"),
        stock("11477", x=2, z=1),
        stock("3005", z=1),
        stock("3005", z=4),
        stock("3005", z=7),
    )
    allowed = np.ones((4, 3, 12), bool)
    state = a.Assembly.build(parts, allowed, frozenset(), 20, a.Work())
    with pytest.raises(ValueError, match="support"):
        state.propose({2}, (stock("54200", z=1),), 20, a.Work())
    # Body ends at z=4; only the upper stud occupies the protected z=4.25 cell.
    base = (stock("3020"), stock("11477", x=2, z=1))
    protected = frozenset(((1, 1, 17),))
    clean = a.Assembly.build(base, allowed, protected, 20, a.Work())
    with pytest.raises(ValueError, match="protected stud"):
        clean.propose(set(), (stock("3005", z=1),), 20, a.Work())


def test_matching_curve_contact_cannot_exempt_a_different_intruding_stud(monkeypatch):
    base, curve = stock("3024"), stock("11477", z=1)
    boxes = m.stud_clearance_boxes_mm

    def extra_stud(placement):
        original = boxes(placement)
        if placement == base:
            connector, box = original[0]
            x, y, z = connector.coordinate
            return original + ((replace(connector, coordinate=(x, y, z + 0.25)), box),)
        return original

    monkeypatch.setattr(m, "stud_clearance_boxes_mm", extra_stud)
    assert m.nominal_contact(base, curve)
    with pytest.raises(ValueError, match="clearance"):
        m.validate_fixture((base, curve))
    with pytest.raises(ValueError, match="clearance"):
        a.Assembly.build((base, curve), np.ones((3, 2, 4), bool), frozenset(), 20, a.Work())


def test_generated_mixed_replacements_preserve_curve_and_dependencies():
    from app.conversion.v83_mechanics import AssemblyIndex

    parts, allowed, target, regions, protected = fixture()
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    result = r.reconstruct(
        parts,
        allowed,
        regions,
        evidence(index, target),
        len(parts),
        admission=old.Admission(frozenset(old.EXPERIMENTAL_IDS)),
        protected=protected,
    )
    assert len(result.transactions) == 3
    assert {p.brick_type.part_id for p in result.placements} >= {
        "54200",
        "3039",
        "3298",
        "11477",
        "4286",
    }
    assert tuple(p for p in parts if p.brick_type.part_id == "11477") == tuple(
        p for p in result.placements if p.brick_type.part_id == "11477"
    )
    assert stock("3024", x=10, y=3, z=5) in result.placements
    result.state.audit(len(parts), a.Work())
    m.validate_fixture(result.placements)
    assert tuple(index.placements.values()) == parts


def test_independent_rejection_rolls_back_with_retained_curve(monkeypatch):
    from app.conversion.v83_mechanics import AssemblyIndex

    parts, allowed, target, regions, protected = fixture()
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    audit = a.Assembly.audit

    def reject(self, cap, work):
        audit(self, cap, work)
        if self.version:
            raise ValueError("injected independent curved-stock rejection")

    monkeypatch.setattr(a.Assembly, "audit", reject)
    result = r.reconstruct(
        parts,
        allowed,
        regions[:1],
        evidence(index, target),
        len(parts),
        admission=old.Admission(frozenset(("54200",))),
        protected=protected,
    )
    assert result.placements == parts and not result.transactions
    assert result.state.version == 0 and not result.state.lineage
    assert result.state.next_id == len(parts)
    assert any(str(c["failure"]).startswith("independent validation:") for c in result.candidates)
