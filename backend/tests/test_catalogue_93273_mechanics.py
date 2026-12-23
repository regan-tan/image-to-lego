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
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, ldraw_source_frame, rotate_part_local
from app.conversion.part_geometry import load_part_geometry

ROOT = Path(__file__).parents[2]


def part(key: str, x: int, y: int, z: int, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def test_source_closure_and_exact_regeneration() -> None:
    source = ROOT / "part_geometry/ldraw_source"
    manifest = loads((ROOT / "part_geometry/milestone-12b1b-93273-provenance.json").read_text())
    paths = referenced_source_files(source, "93273.dat")
    assert {p.relative_to(source).as_posix() for p in paths} == set(manifest["files"])
    for path in paths:
        assert (
            sha256(path.read_bytes()).hexdigest()
            == manifest["files"][path.relative_to(source).as_posix()]["retainedSha256"]
        )
    generated = import_part_geometry(
        source, source_file="93273.dat", source_frame=ldraw_source_frame("93273")
    )
    assert (
        generated.to_json_bytes()
        == (ROOT / "backend/app/conversion/part_geometry_assets/93273.json").read_bytes()
    )


def test_curved_body_contains_authored_surface_and_preserves_step() -> None:
    body = q.qualified_body("93273")
    assert body.contains((0, 0.5, 0)) and body.contains((2, 0.5, 1))
    assert not body.contains((2, 0.5, 0.9))
    assert body.contains((2, 0.5, 2.00002))
    assert not body.contains((0.2, 0.5, 1.5))
    asset = load_part_geometry("93273")
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    for triangle in vertices[np.asarray(asset.indices).reshape(-1, 3)]:
        for weights in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1 / 3, 1 / 3, 1 / 3)):
            assert body.contains(tuple(np.asarray(weights) @ triangle))
    triangles = q.body_triangles_mm(part("93273", 0, 0, 0))
    volumes = []
    for component in triangles.reshape(-1, 12, 3, 3):
        mesh = trimesh.Trimesh(
            vertices=component.reshape(-1, 3), faces=np.arange(36).reshape(-1, 3)
        )
        assert mesh.is_watertight and mesh.volume > 0
        volumes.append(mesh.volume)
    assert sum(volumes) == pytest.approx(body.volume_mm3)
    assert not q.bodies_overlap(part("93273", 0, 0, 0), part("3024", 1, 0, 0))
    assert q.bodies_overlap(part("93273", 0, 0, 0), part("3024", 0, 0, 0))


@pytest.mark.parametrize(
    ("key", "receivers"),
    [
        ("93273", ((0.5, 0.5), (3.5, 0.5))),
        ("88930", tuple((x, y) for x in (0.5, 1.5, 2.5, 3.5) for y in (0.5, 1.5))),
    ],
)
def test_authored_surfaces_do_not_intrude_sampled_nominal_stud_interior(key, receivers) -> None:
    asset = load_part_geometry(key)
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    triangles = vertices[np.asarray(asset.indices).reshape(-1, 3)]
    normals = np.asarray(
        [(np.cos((i + 0.5) * np.pi / 8), np.sin((i + 0.5) * np.pi / 8)) for i in range(16)]
    )
    # The source stud is a 16-sided radius-6 LDU cylinder. Ignore its exact
    # boundary and the insertion-plane/cap surfaces to avoid decimal roundoff.
    for a in range(21):
        for b in range(21 - a):
            points = np.einsum("i,nij->nj", np.asarray((a, b, 20 - a - b)) / 20, triangles)
            points = points[(points[:, 2] > 0.001) & (points[:, 2] < 0.499)]
            for x, y in receivers:
                projections = (points[:, :2] - (x, y)) @ normals.T
                assert not np.any(projections.max(axis=1) < 0.3 * np.cos(np.pi / 16) - 0.0001)


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_grounded_receivers_and_independent_audit(angle: int) -> None:
    shape_part = part("93273", 1, 1, 1, angle)
    frame = PartLocalFrame(4, 1, 2)
    centres = [rotate_part_local((x, 0.5, 0), frame, angle) for x in (0.5, 3.5)]
    supports = tuple(part("3024", int(x + 0.5), int(y + 0.5), 0) for x, y, _ in centres)
    parts = (*supports, shape_part)
    shape = geometry(shape_part)
    assert len(shape.receivers) == 2 and not shape.studs
    state = Assembly.build(parts, np.ones((10, 10, 6), dtype=bool), frozenset(), 3, Work())
    assert state.edges == frozenset({(0, 2), (1, 2)})
    assert state.grounded == frozenset({0, 1, 2})
    state.audit(3, Work())
    cached = GeometryCache().get(shape_part, Work())
    assert shape.receivers == cached.receivers and shape.coverage == cached.coverage
    for a, b in zip(shape.bodies, cached.bodies, strict=True):
        np.testing.assert_array_equal(a, b)
    for local, world in zip(q.qualified_body("93273").prisms(), shape.bodies, strict=True):
        transformed = np.asarray([rotate_part_local(tuple(p), frame, angle) for p in local])
        np.testing.assert_allclose(world, (transformed + (1, 1, 1)) * (8, 8, 3.2))
    asset = load_part_geometry("93273")
    assert asset is not None
    vertices = np.asarray(asset.positions).reshape(-1, 3)
    x, y, z = vertices.T
    rx, ry = {0: (x, y), 90: (y, 4 - x), 180: (4 - x, 1 - y), 270: (1 - y, x)}[angle]
    rotated = np.asarray([rotate_part_local(tuple(p), frame, angle) for p in vertices])
    np.testing.assert_allclose(rotated, np.column_stack((rx, ry, z)))
    assert q.world_occupancy(shape_part, positive_volume=True)


def test_rejections_and_disabled_raised_receivers() -> None:
    slope = part("93273", 1, 1, 1)
    allowed = np.ones((10, 10, 6), dtype=bool)

    def build(parts, permission=allowed, protected=frozenset()):
        return Assembly.build(parts, permission, protected, 5, Work())

    with pytest.raises(ValueError, match="support unreachable"):
        build((slope,))
    with pytest.raises(ValueError, match="support unreachable"):
        build((part("3024", 2, 1, 0), slope))
    with pytest.raises(ValueError, match="stud clearance"):
        build((part("3024", 1, 1, 0), part("3024", 4, 1, 0), slope, part("3024", 2, 1, 1)))
    with pytest.raises(ValueError, match="body collision"):
        build((part("3024", 1, 1, 0), slope, slope))
    with pytest.raises(ValueError, match="manufactured colour"):
        build((replace(slope, color="red"),))
    denied = allowed.copy()
    denied[1, 1, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        build((slope,), denied)
    with pytest.raises(ValueError, match="protected volume"):
        build((slope,), allowed, frozenset({(4, 4, 4)}))
    with pytest.raises(ValueError, match="bounds"):
        build((part("93273", 9, 1, 0),))
