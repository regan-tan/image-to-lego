"""Scoped mechanical and geometry evidence for the 93606 source variant."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work, geometry, permissions
from app.conversion.mechanical_connectors import MechanicalInterfaceKind
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local
from scripts.run_catalogue_milestone_9a2 import run

ROOT = Path(__file__).resolve().parents[2]


def part(key: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def test_source_profile_and_stepped_body() -> None:
    asset = json.loads(
        (ROOT / "backend/app/conversion/part_geometry_assets/93606.json").read_text()
    )
    vertices = np.asarray(asset["positions"]).reshape(-1, 3)
    triangles = vertices[np.asarray(asset["indices"]).reshape(-1, 3)]
    body = q.qualified_body("93606")
    for point in vertices:
        assert body.contains(tuple(point)), point
    for triangle in triangles:
        for weights in ((1 / 3, 1 / 3, 1 / 3), (0.5, 0.5, 0), (0, 0.5, 0.5)):
            assert body.contains(tuple(np.asarray(weights) @ triangle))
    assert not body.contains((2.5, 1, 0.9))
    assert body.contains((2.5, 1, 1))
    assert not body.contains((3.5, 1, 1.9))
    assert body.contains((3.5, 1, 2))
    assert body.contains((0, 1, 0.5))
    assert not body.contains((0, 1, 0.51))


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_base_receivers_and_quarter_turns(angle: int) -> None:
    upper = part("93606", 2, 3, 1, angle)
    connectors = q.qualification_connectors(upper)
    assert len(connectors) == 4
    assert all(c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER for c in connectors)
    expected = set()
    for x, y in ((0.5, 0.5), (0.5, 1.5), (1.5, 0.5), (1.5, 1.5)):
        rx, ry = {0: (x, y), 90: (y, 4 - x), 180: (4 - x, 2 - y), 270: (2 - y, x)}[angle]
        expected.add((rx + 2, ry + 3, 1))
    assert {c.coordinate for c in connectors} == expected
    x, y, _ = min(expected)
    support = part("3024", int(x - 0.5), int(y - 0.5))
    assert q.nominal_contact(support, upper)
    q.validate_fixture((support, upper))
    assert not q.nominal_contact(part("3024", 0, 0), upper)
    local = q.local_occupancy("93606", positive_volume=True)
    world = q.world_occupancy(upper, positive_volume=True)
    for x, y, z in local:
        rx, ry = {0: (x, y), 90: (y, 15 - x), 180: (15 - x, 7 - y), 270: (7 - y, x)}[angle]
        assert (rx + 8, ry + 12, z + 4) in world


def test_shadow_grid_frame_and_unsupported_raised_studs() -> None:
    frame = ldraw_source_frame("93606")
    base = {(x, 24, z) for x in (-10, 10) for z in (-30, -10)}
    assert {ldraw_to_part_local(p, frame) for p in base} == {
        (x, y, 0) for x in (0.5, 1.5) for y in (0.5, 1.5)
    }
    root = (ROOT / "part_geometry/ldraw_source/parts/93606.dat").read_text()
    assert "1 16 0 0 0 1 0 0 0 1 0 0 0 1 s\\93606s01.dat" in root
    upper = part("93606", 1, 1, 1)
    for lower in (part("3024", 3, 1, 1), part("3024", 4, 1, 2)):
        assert not q.nominal_contact(lower, upper)
        with pytest.raises(ValueError, match="stud"):
            q.validate_fixture((upper, lower))
    assert not mixed.nominal_contact(part("93606"), part("3039", z=3))


def test_permissions_collisions_poses_and_rollback() -> None:
    allowed = np.ones((8, 6, 6), bool)
    lower, upper = part("3022", 1, 1), part("3022", 1, 1, 1)
    state = Assembly.build((lower, upper), allowed, frozenset(), 8, Work())
    curved = part("93606", 1, 1, 1)
    shape = geometry(curved)
    denied = allowed.copy()
    denied[1, 1, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        permissions(curved, shape, denied, frozenset(), Work())
    with pytest.raises(ValueError, match="protected volume"):
        permissions(curved, shape, allowed, frozenset({(5, 5, 4)}), Work())
    with pytest.raises(ValueError, match="manufactured colour"):
        permissions(replace(curved, color="yellow"), shape, allowed, frozenset(), Work())
    with pytest.raises(ValueError, match="body collision"):
        state.propose(set(), (curved,), 8, Work())
    assert tuple(state.placements.values()) == (lower, upper)
    assert state.version == 0
    state.audit(8, Work())
    with pytest.raises(ValueError, match="quarter"):
        q.body_prisms_mm(part("93606", angle=45))
    with pytest.raises(ValueError, match="non-negative"):
        q.body_prisms_mm(part("93606", x=-1))


def test_matched_iterative_fixture_and_audits(tmp_path: Path) -> None:
    output = tmp_path / "fixture"
    run(output)
    result = json.loads((output / "results.json").read_text())
    control, treatment = result["arms"]["control"], result["arms"]["treatment"]
    assert control["surviving93606"] == 0
    assert treatment["surviving93606"] == 1
    assert len(treatment["transactions"]) == 1
    assert control["independentFinalAudit"]["passed"]
    assert treatment["independentFinalAudit"]["passed"]
    assert (
        treatment["nominalMetrics"]["sourceSurfaceLossMm"]
        < control["nominalMetrics"]["sourceSurfaceLossMm"]
    )
