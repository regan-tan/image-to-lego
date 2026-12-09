"""Check authored render origins against pinned source frames, without changing assets."""

from pathlib import Path

import pytest

from app.conversion.ldraw_importer import (
    IDENTITY,
    ORIGIN,
    Point,
    _normalize_point,
    _read_file,
    import_part_geometry,
)
from app.conversion.part_coordinates import ldraw_source_frame

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "part_id", ["3001", "4286", "54200", "3039", "3298", "50950", "3040b", "11477"]
)
def test_pinned_mesh_and_source_frame_share_canonical_origin(part_id: str) -> None:
    library = ROOT / "part_geometry" / "ldraw_source"
    frame = ldraw_source_frame(part_id)
    filename = f"{frame.ldraw_id}.dat"
    geometry = import_part_geometry(library, source_file=filename, source_frame=frame)
    assert (
        geometry.to_json_bytes()
        == (ROOT / "backend/app/conversion/part_geometry_assets" / f"{part_id}.json").read_bytes()
    )
    triangles: list[tuple[Point, Point, Point]] = []
    _read_file(library, library / "parts" / filename, IDENTITY, ORIGIN, False, (), triangles)
    points = [
        _normalize_point(point, frame.long_axis) for triangle in triangles for point in triangle
    ]
    minimum = tuple(min(point[axis] for point in points) for axis in range(3))
    assert tuple(
        minimum[i] + frame.ldraw_origin_in_part_local[i] for i in range(3)
    ) == pytest.approx((0, 0, 0), abs=1e-6)
