"""Offline nominal qualification of the exact 4032a visual source."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as reconstruction
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work, geometry, permissions
from app.conversion.mechanical_connectors import MechanicalInterfaceKind
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local
from scripts.run_catalogue_milestone_9a1a import run

ROOT = Path(__file__).resolve().parents[2]


def placement(part_id: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[part_id], GridPosition(x, y, z), angle, "yellow")


def test_authored_body_vertices_fit_octagonal_envelope() -> None:
    asset = json.loads((ROOT / "backend/app/conversion/part_geometry_assets/4032.json").read_text())
    points = np.asarray(asset["positions"]).reshape(-1, 3)
    body = points[points[:, 2] <= 1]
    dx, dy = abs(body[:, 0] - 1), abs(body[:, 1] - 1)
    assert np.all(dx <= q.ROUND_RADIUS_STUDS)
    assert np.all(dy <= q.ROUND_RADIUS_STUDS)
    assert np.all(dx + dy <= np.sqrt(2) * q.ROUND_RADIUS_STUDS)
    assert body[:, 2].min() == 0
    assert body[:, 2].max() == 1
    assert points[:, 2].max() == 1.5


def test_source_stud_group_and_shadow_grid_map_to_expected_points() -> None:
    root = (ROOT / "part_geometry/ldraw_source/parts/4032a.dat").read_text()
    group = (ROOT / "part_geometry/ldraw_source/p/stug10-2x2.dat").read_text()
    assert "stug10-2x2.dat" in root
    rows = [line.split() for line in group.splitlines() if line.startswith("1 16 ")]
    studs = {tuple(float(value) for value in row[2:5]) for row in rows}
    assert studs == {(-10, 0, -10), (-10, 0, 10), (10, 0, -10), (10, 0, 10)}
    receivers = {(x, 8, z) for x in (-10, 10) for z in (-10, 10)}
    frame = ldraw_source_frame("4032")
    assert {ldraw_to_part_local(p, frame) for p in studs} == {
        (x, y, 1) for x in (0.5, 1.5) for y in (0.5, 1.5)
    }
    assert {ldraw_to_part_local(p, frame) for p in receivers} == {
        (x, y, 0) for x in (0.5, 1.5) for y in (0.5, 1.5)
    }


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_interfaces_and_rectangular_support(angle: int) -> None:
    upper = placement("4032", 2, 3, 1, angle)
    connectors = q.qualification_connectors(upper)
    for kind, z in (
        (MechanicalInterfaceKind.STUD_RECEIVER, 1),
        (MechanicalInterfaceKind.MALE_STUD, 2),
    ):
        assert {c.coordinate for c in connectors if c.interface_kind == kind} == {
            (x, y, z) for x in (2.5, 3.5) for y in (3.5, 4.5)
        }
    lower = placement("3024", 2, 3)
    assert q.nominal_contact(lower, upper)
    q.validate_fixture((lower, upper))
    assert not q.nominal_contact(placement("3024", 1, 3), upper)
    assert not q.nominal_contact(placement("4032", 2, 3), upper)


def test_round_collision_occupancy_and_invalid_pose() -> None:
    part = placement("4032", 2, 2)
    assert q.bodies_overlap(part, placement("3024", 2, 2))
    assert not q.bodies_overlap(part, placement("3024", 5, 2))
    centre = q.local_occupancy("4032", positive_volume=False)
    positive = q.local_occupancy("4032", positive_volume=True)
    assert centre < positive
    assert (0, 0, 0) not in centre
    assert (4, 4, 0) in centre
    with pytest.raises(ValueError, match="quarter"):
        q.body_prisms_mm(placement("4032", angle=45))
    with pytest.raises(ValueError, match="non-negative"):
        q.body_prisms_mm(placement("4032", x=-1))
    with pytest.raises(ValueError, match="collision"):
        q.validate_fixture((part, placement("3024", 2, 2)))
    with pytest.raises(ValueError, match="Protected"):
        q.validate_fixture((part,), forbidden=(placement("3024", 2, 2),))
    record = reconstruction.Candidate(0, (2, 2, 0), part).record()
    assert "positiveVolumeEnvelopeOccupancy" in record
    assert "positiveVolumeOccupancy" not in record


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_rotated_footprint_and_no_central_axle_interface(angle: int) -> None:
    part = placement("4032", 2, 3, 1, angle)
    occupied = q.world_occupancy(part, positive_volume=True)
    local = q.local_occupancy("4032", positive_volume=True)
    for x, y, z in local:
        rx, ry = {
            0: (x, y),
            90: (y, 7 - x),
            180: (7 - x, 7 - y),
            270: (7 - y, x),
        }[angle]
        assert (rx + 8, ry + 12, z + 4) in occupied
    assert all(c.coordinate[:2] != (3, 4) for c in q.qualification_connectors(part))
    assert not mixed.nominal_contact(placement("4032", 2, 3), part)
    with pytest.raises(ValueError, match="stud"):
        mixed.validate_fixture((placement("4032", 2, 3), part))


def test_permissions_and_rejected_transaction_leave_baseline_unchanged() -> None:
    allowed = np.ones((6, 6, 4), dtype=bool)
    lower, upper = placement("3022", 2, 2), placement("3022", 2, 2, 1)
    state = Assembly.build((lower, upper), allowed, frozenset(), 8, Work())
    part = placement("4032", 2, 2, 1)
    shape = geometry(part)
    denied = allowed.copy()
    denied[2, 2, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        permissions(part, shape, denied, frozenset(), Work())
    edge = placement("4032", 0, 0, 1)
    with pytest.raises(ValueError, match="material permission"):
        permissions(edge, geometry(edge), allowed, frozenset(), Work())
    with pytest.raises(ValueError, match="protected volume"):
        permissions(part, shape, allowed, frozenset({(9, 9, 4)}), Work())
    with pytest.raises(ValueError, match="manufactured colour"):
        permissions(replace(part, color="black"), shape, allowed, frozenset(), Work())
    with pytest.raises(ValueError, match="body collision"):
        state.propose(set(), (part,), 8, Work())
    assert tuple(state.placements.values()) == (lower, upper)
    assert state.version == 0


def test_iterative_fixture_compares_control_and_round_candidate(tmp_path: Path) -> None:
    output = tmp_path / "fixture"
    run(output)
    result = json.loads((output / "results.json").read_text())
    control = result["arms"]["control"]
    treatment = result["arms"]["treatment"]
    assert control["surviving4032"] == 0
    assert treatment["surviving4032"] == 1
    assert len(treatment["transactions"]) == 1
    assert treatment["independentFinalAudit"]["passed"]
    assert (
        treatment["nominalMetrics"]["sourceSurfaceLossMm"]
        < control["nominalMetrics"]["sourceSurfaceLossMm"]
    )
