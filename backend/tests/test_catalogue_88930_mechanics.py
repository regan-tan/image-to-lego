from dataclasses import replace
from hashlib import sha256
from json import loads
from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, GeometryCache, Work, geometry
from app.conversion.ldraw_importer import import_part_geometry, referenced_source_files
from app.conversion.mechanical_connectors import (
    matching_vertical_connectors,
    mechanical_connector_report,
    resolve_part_mechanical_metadata,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, ldraw_source_frame, rotate_part_local
from app.conversion.part_geometry import load_part_geometry

ROOT = Path(__file__).parents[2]


def part(key: str, x: int, y: int, z: int, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def test_source_closure_and_exact_regeneration() -> None:
    source = ROOT / "part_geometry/ldraw_source"
    manifest = loads((ROOT / "part_geometry/milestone-12b1b-88930-provenance.json").read_text())
    paths = referenced_source_files(source, "88930.dat")
    assert {p.relative_to(source).as_posix() for p in paths} == set(manifest["files"])
    for path in paths:
        assert (
            sha256(path.read_bytes()).hexdigest()
            == manifest["files"][path.relative_to(source).as_posix()]["retainedSha256"]
        )
    generated = import_part_geometry(
        source, source_file="88930.dat", source_frame=ldraw_source_frame("88930")
    )
    assert (
        generated.to_json_bytes()
        == (ROOT / "backend/app/conversion/part_geometry_assets/88930.json").read_bytes()
    )


def test_transverse_curved_body_contains_authored_surface() -> None:
    body = q.qualified_body("88930")
    assert body.contains((2, 0, 0.5)) and body.contains((2, 2, 2.000008))
    assert not body.contains((2, 0.2, 1.5))
    asset = load_part_geometry("88930")
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    for triangle in vertices[np.asarray(asset.indices).reshape(-1, 3)]:
        for weights in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1 / 3, 1 / 3, 1 / 3)):
            assert body.contains(tuple(np.asarray(weights) @ triangle))
    triangles = q.body_triangles_mm(part("88930", 0, 0, 0))
    volumes = []
    for component in triangles.reshape(-1, 12, 3, 3):
        mesh = trimesh.Trimesh(
            vertices=component.reshape(-1, 3), faces=np.arange(36).reshape(-1, 3)
        )
        assert mesh.is_watertight and mesh.volume > 0
        volumes.append(mesh.volume)
    assert sum(volumes) == pytest.approx(body.volume_mm3)
    assert body.volume_mm3 < 4 * 2 * 2 * 8 * 8 * 3.2
    assert q.bodies_overlap(part("88930", 0, 0, 0), part("3024", 0, 0, 0))
    assert not q.bodies_overlap(part("88930", 0, 0, 0), part("3024", 0, 2, 0))


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_all_receivers_grounding_and_independent_audit(angle: int) -> None:
    parts = (part("3020", 1, 1, 0, angle), part("88930", 1, 1, 1, angle))
    shape = geometry(parts[1])
    assert len(shape.receivers) == 8 and not shape.studs
    frame = PartLocalFrame(4, 2, 2)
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
    state = Assembly.build(parts, np.ones((10, 10, 6), dtype=bool), frozenset(), 2, Work())
    assert state.edges == frozenset({(0, 1)}) and state.grounded == frozenset({0, 1})
    state.audit(2, Work())
    cached = GeometryCache().get(parts[1], Work())
    assert shape.receivers == cached.receivers and shape.coverage == cached.coverage
    for a, b in zip(shape.bodies, cached.bodies, strict=True):
        np.testing.assert_array_equal(a, b)
    for local, world in zip(q.qualified_body("88930").prisms(), shape.bodies, strict=True):
        transformed = np.asarray([rotate_part_local(tuple(p), frame, angle) for p in local])
        np.testing.assert_allclose(world, (transformed + (1, 1, 1)) * (8, 8, 3.2))
    asset = load_part_geometry("88930")
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    x, y, z = vertices.T
    rx, ry = {0: (x, y), 90: (y, 4 - x), 180: (4 - x, 2 - y), 270: (2 - y, x)}[angle]
    rotated = np.asarray([rotate_part_local(tuple(p), frame, angle) for p in vertices])
    np.testing.assert_allclose(rotated, np.column_stack((rx, ry, z)))
    local = q.local_occupancy("88930", positive_volume=True)
    assert len(q.world_occupancy(parts[1], positive_volume=True)) == len(local)


def test_unsupported_interfaces_and_validation_failures() -> None:
    slope = part("88930", 1, 1, 1)
    assert not geometry(slope).studs
    metadata = resolve_part_mechanical_metadata(PART_BY_ID["88930"])
    assert metadata is not None
    assert mechanical_connector_report(PART_BY_ID["88930"], metadata, ())["topProvenance"] is None
    allowed = np.ones((10, 10, 6), dtype=bool)

    def build(parts, permission=allowed, protected=frozenset()):
        return Assembly.build(parts, permission, protected, 5, Work())

    with pytest.raises(ValueError, match="support unreachable"):
        build((slope,))
    with pytest.raises(ValueError, match="body collision"):
        build((part("3024", 1, 1, 0), slope, slope))
    with pytest.raises(ValueError, match="stud clearance"):
        build((part("24299", 1, 1, 0), slope))
    with pytest.raises(ValueError, match="manufactured colour"):
        build((replace(slope, color="red"),))
    denied = allowed.copy()
    denied[1, 1, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        build((slope,), denied)
    with pytest.raises(ValueError, match="protected volume"):
        build((slope,), allowed, frozenset({(4, 4, 4)}))
    with pytest.raises(ValueError, match="bounds"):
        build((part("88930", 9, 1, 0),))
