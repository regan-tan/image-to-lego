"""Offline nominal mechanics for unreinforced 3941; no manufactured colour claim."""

import json
from pathlib import Path

import numpy as np
import pytest

from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import geometry
from app.conversion.ldraw_importer import IDENTITY, ORIGIN, _read_file
from app.conversion.mechanical_connectors import MechanicalInterfaceKind
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local
from app.conversion.specialised_reconstruction import Admission

ROOT = Path(__file__).resolve().parents[2]


def placement(key: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def test_authored_source_and_rebased_asset_fit_round_envelope() -> None:
    root = ROOT / "part_geometry/ldraw_source"
    triangles = []
    _read_file(root, root / "parts/3941.dat", IDENTITY, ORIGIN, False, (), triangles)
    frame = ldraw_source_frame("3941")
    source = np.asarray([ldraw_to_part_local(p, frame) for tri in triangles for p in tri])
    asset = json.loads((ROOT / "backend/app/conversion/part_geometry_assets/3941.json").read_text())
    rebased = np.asarray(asset["positions"]).reshape(-1, 3)
    assert source.min(axis=0) == pytest.approx((-0.0000252455, -0.0000252455, 0))
    assert source.max(axis=0) == pytest.approx((2.0000252455, 2.0000252455, 3.5))
    assert np.max(abs(source[:, :2] - 1)) < q.ROUND_RADIUS_STUDS
    for points in (source, rebased):
        body = points[points[:, 2] <= 3]
        xy = abs(body[:, :2] - 1)
        assert np.all(xy <= q.ROUND_RADIUS_STUDS)
        assert np.all(xy.sum(axis=1) <= np.sqrt(2) * q.ROUND_RADIUS_STUDS)


def test_source_and_shadow_grid_map_to_independent_positions() -> None:
    root = (ROOT / "part_geometry/ldraw_source/parts/3941.dat").read_text()
    subpart = (ROOT / "part_geometry/ldraw_source/parts/s/3941s01.dat").read_text()
    assert "1 16 0 0 0 1 0 0 0 1 0 0 0 1 s\\3941s01.dat" in root
    assert "stug10-2x2.dat" in subpart
    frame = ldraw_source_frame("3941")
    for source_y, expected_z in ((0, 3), (24, 0)):
        assert {
            ldraw_to_part_local((x, source_y, z), frame) for x in (-10, 10) for z in (-10, 10)
        } == {(x, y, expected_z) for x in (0.5, 1.5) for y in (0.5, 1.5)}


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_interfaces_rotations_rectangular_support_and_restrictions(angle: int) -> None:
    upper = placement("3941", 2, 3, 1, angle)
    local_prisms = q.RoundBody(q.PartLocalFrame(2, 2, 3)).prisms()
    for local, world_prism in zip(local_prisms, q.body_prisms_mm(upper), strict=True):
        for (x, y, z), actual in zip(local, world_prism, strict=True):
            rx, ry = {0: (x, y), 90: (y, 2 - x), 180: (2 - x, 2 - y), 270: (2 - y, x)}[angle]
            assert actual == pytest.approx(((rx + 2) * 8, (ry + 3) * 8, (z + 1) * 3.2))
    connectors = q.qualification_connectors(upper)
    for kind, z in (
        (MechanicalInterfaceKind.STUD_RECEIVER, 1),
        (MechanicalInterfaceKind.MALE_STUD, 4),
    ):
        assert {c.coordinate for c in connectors if c.interface_kind == kind} == {
            (x, y, z) for x in (2.5, 3.5) for y in (3.5, 4.5)
        }
    support = placement("3024", 2, 3)
    assert q.nominal_contact(support, upper)
    q.validate_fixture((support, upper))
    assert not q.nominal_contact(placement("3024", 0, 0), upper)
    assert not mixed.nominal_contact(placement("4032", 2, 3), upper)
    assert all(c.coordinate[:2] != (3, 4) for c in connectors)
    local = q.local_occupancy("3941", positive_volume=True)
    world = q.world_occupancy(upper, positive_volume=True)
    for x, y, z in local:
        rx, ry = {0: (x, y), 90: (y, 7 - x), 180: (7 - x, 7 - y), 270: (7 - y, x)}[angle]
        assert (rx + 8, ry + 12, z + 4) in world


def test_collisions_protection_pose_and_admission_fail_closed() -> None:
    brick = placement("3941", 2, 2)
    assert q.bodies_overlap(brick, placement("3024", 2, 2))
    with pytest.raises(ValueError, match="collision"):
        q.validate_fixture((brick, placement("3024", 2, 2)))
    with pytest.raises(ValueError, match="Protected"):
        q.validate_fixture((brick,), forbidden=(placement("3024", 2, 2),))
    with pytest.raises(ValueError, match="stud"):
        q.validate_fixture((brick, placement("4032", 2, 2, 3)))
    with pytest.raises(ValueError, match="quarter"):
        q.body_prisms_mm(placement("3941", angle=45))
    with pytest.raises(ValueError, match="non-negative"):
        q.body_prisms_mm(placement("3941", x=-1))
    assert not PART_BY_ID["3941"].verified_color_ids
    with pytest.raises(ValueError):
        Admission(frozenset({"3941"}))
    with pytest.raises(ValueError, match="unevaluated"):
        geometry(brick)
