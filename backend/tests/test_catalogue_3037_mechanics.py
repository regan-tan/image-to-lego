from dataclasses import replace
from json import loads
from math import sqrt
from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, GeometryCache, Work, geometry
from app.conversion.mechanical_connectors import (
    MechanicalInterfaceKind,
    matching_vertical_connectors,
    resolve_part_mechanical_metadata,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.part_geometry import load_part_geometry


def placement(key: str, x: int, y: int, z: int, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def fixture(angle: int) -> tuple[BrickPlacement, ...]:
    frame = PartLocalFrame(4, 2, 3)
    corners = [rotate_part_local((x, y, 3), frame, angle) for x in (0, 4) for y in (1, 2)]
    x = int(min(point[0] for point in corners)) + 1
    y = int(min(point[1] for point in corners)) + 1
    return (
        placement("3020", 1, 1, 0, angle),
        placement("3037", 1, 1, 1, angle),
        placement("3710", x, y, 4, angle),
    )


def test_transverse_body_contains_authored_envelope_and_is_not_a_box() -> None:
    body = q.qualified_body("3037")
    assert body.volume_mm3 == pytest.approx(3891.2)
    assert body.contains((2, 0, 0.5))
    assert body.contains((2, 0.5, 1.75))
    assert not body.contains((2, 0.5, 1.751))
    assert body.contains((2, 1.5, 3))
    assert not body.contains((2, 1.5, 3.001))
    asset = load_part_geometry("3037")
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    for triangle in vertices[np.asarray(asset.indices).reshape(-1, 3)]:
        for weights in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1 / 3, 1 / 3, 1 / 3)):
            point = np.asarray(weights) @ triangle
            if point[2] <= 3:
                assert body.contains(tuple(point))
    triangles = q.body_triangles_mm(placement("3037", 0, 0, 0))
    volume = 0.0
    for component in triangles.reshape(-1, 12, 3, 3):
        mesh = trimesh.Trimesh(
            vertices=component.reshape(-1, 3), faces=np.arange(36).reshape(-1, 3)
        )
        assert mesh.is_watertight and mesh.volume > 0
        volume += mesh.volume
    assert volume == pytest.approx(body.volume_mm3)
    assert len(q.local_occupancy("3037", positive_volume=True)) == 1312
    assert not q.bodies_overlap(placement("3037", 0, 0, 0), placement("3024", 0, 0, 3))
    assert q.bodies_overlap(placement("3037", 0, 0, 0), placement("3024", 0, 1, 2))


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_grounded_all_interfaces_and_independent_audit(angle: int) -> None:
    parts = fixture(angle)
    shape = geometry(parts[1])
    assert len(shape.receivers) == 8 and len(shape.studs) == 4
    frame = PartLocalFrame(4, 2, 3)
    expected = {
        tuple(
            a + b
            for a, b in zip(rotate_part_local((x, y, 0), frame, angle), (1, 1, 1), strict=True)
        )
        for x in (0.5, 1.5, 2.5, 3.5)
        for y in (0.5, 1.5)
    }
    assert {c.coordinate for c in shape.receivers} == expected
    assert (
        len(matching_vertical_connectors(q.qualification_connectors(parts[0]), shape.receivers))
        == 8
    )
    upper_receivers = geometry(parts[2]).receivers
    assert (
        len(matching_vertical_connectors(q.qualification_connectors(parts[1]), upper_receivers))
        == 4
    )
    state = Assembly.build(parts, np.ones((10, 10, 8), dtype=bool), frozenset(), 3, Work())
    assert state.edges == frozenset({(0, 1), (1, 2)})
    assert state.grounded == frozenset({0, 1, 2})
    state.audit(3, Work())
    cache = GeometryCache()
    cached = cache.get(parts[1], Work())
    assert all(np.array_equal(a, b) for a, b in zip(shape.bodies, cached.bodies, strict=True))
    assert shape.receivers == cached.receivers and shape.positive_volume == cached.positive_volume
    local = q.local_occupancy("3037", positive_volume=True)
    expected_cells = set()
    for x, y, z in local:
        rx, ry = {0: (x, y), 90: (y, 15 - x), 180: (15 - x, 7 - y), 270: (7 - y, x)}[angle]
        expected_cells.add((rx + 4, ry + 4, z + 4))
    assert q.world_occupancy(parts[1], positive_volume=True) == expected_cells
    for local_prism, world_prism in zip(
        q.qualified_body("3037").prisms(), shape.bodies, strict=True
    ):
        expected_prism = np.asarray(
            [rotate_part_local(tuple(p), frame, angle) for p in local_prism]
        )
        assert np.allclose(world_prism, (expected_prism + (1, 1, 1)) * (8, 8, 3.2))


def test_interface_scope_and_rejections() -> None:
    slope = placement("3037", 1, 1, 1)
    meta = resolve_part_mechanical_metadata(PART_BY_ID["3037"])
    assert meta is not None
    evidence_path = Path(__file__).parents[2] / "part_geometry/milestone-12b1a3-3037-mechanics.json"
    evidence = loads(evidence_path.read_text())
    assert {
        c.coordinate
        for c in meta.connectors
        if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
    } == {tuple(p) for p in evidence["canonicalReceivers"]}
    assert {
        c.coordinate
        for c in meta.connectors
        if c.interface_kind == MechanicalInterfaceKind.MALE_STUD
    } == {tuple(p) for p in evidence["canonicalStuds"]}
    # Source tube centres are ten LDU away in each horizontal axis; the
    # 8-LDU tube and 6-LDU stud radii leave a small positive nominal gap.
    assert sqrt(10**2 + 10**2) > 8 + 6
    assert [grid["depthLdu"] for grid in evidence["femaleGrids"]] == [20, 4]
    assert (
        sum(c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER for c in meta.connectors) == 8
    )
    assert sum(c.interface_kind == MechanicalInterfaceKind.MALE_STUD for c in meta.connectors) == 4
    assert not any(c.coordinate == (1.0, 0.5, 0.0) for c in meta.connectors)
    assert not q.nominal_contact(placement("3037", 0, 0, 0), placement("3039", 0, 1, 3))
    allowed = np.ones((10, 10, 8), dtype=bool)

    def build(parts, permission=allowed, protected=frozenset()):
        return Assembly.build(parts, permission, protected, 5, Work())

    with pytest.raises(ValueError, match="support unreachable"):
        build((slope,))
    with pytest.raises(ValueError, match="body collision"):
        build((placement("3024", 1, 1, 0), slope, slope))
    with pytest.raises(ValueError, match="manufactured colour"):
        build((replace(slope, color="red"),))
    denied = allowed.copy()
    denied[1, 1, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        build((slope,), denied)
    with pytest.raises(ValueError, match="protected volume"):
        build((slope,), allowed, frozenset({(4, 4, 4)}))
    with pytest.raises(ValueError, match="bounds"):
        build((placement("3037", 9, 1, 0),))
    with pytest.raises(ValueError, match="stud clearance"):
        build((placement("3037", 1, 1, 0), placement("24299", 0, 1, 3)))
