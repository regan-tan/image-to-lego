"""Source-backed visual-only catalogue expansion; mechanical admission is separate."""

import json
from pathlib import Path

import numpy as np
import pytest

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local, visual_offset
from app.conversion.part_geometry import load_part_geometry
from app.conversion.specialised_reconstruction import Admission
from app.conversion.v8_outputs import part_triangles
from scripts.export_canonical_ldraw import source_vertices
from scripts.run_catalogue_milestone_5a import authentic_mesh

ROOT = Path(__file__).resolve().parents[2]
NEW_IDS = ("93606", "24299", "24307", "3941", "4032")


def test_new_sources_are_distinct_and_only_reviewed_parts_are_admitted() -> None:
    for part_id in NEW_IDS:
        part = PART_BY_ID[part_id]
        assert part.shape == "visual_only"
        assert not part.fitter_enabled
        if part_id in ("4032", "93606"):
            assert part.verified_color_ids == frozenset(
                {"ldraw:14" if part_id == "4032" else "ldraw:0"}
            )
            assert Admission(frozenset({part_id})).part_ids == frozenset({part_id})
        elif part_id in ("24299", "24307"):
            assert part.verified_color_ids == frozenset({"ldraw:0"})
            assert Admission(frozenset({part_id})).part_ids == frozenset({part_id})
        else:
            assert not part.verified_color_ids
            with pytest.raises(ValueError):
                Admission(frozenset({part_id}))
        asset = json.loads(
            (ROOT / "backend/app/conversion/part_geometry_assets" / f"{part_id}.json").read_text()
        )
        assert asset["source"]["file"] == f"parts/{part.ldraw_id}.dat"
    assert PART_BY_ID["4032"].ldraw_id == "4032a"


def test_source_origins_describe_nominal_lower_footprint() -> None:
    for part_id, point in (
        ("93606", (-20.0, 24.0, -40.0)),
        ("24299", (-20.0, 8.0, -20.0)),
        ("24307", (-20.0, 8.0, -20.0)),
        ("3941", (-20.0, 24.0, -20.0)),
        ("4032", (-20.0, 8.0, -20.0)),
    ):
        assert ldraw_to_part_local(point, ldraw_source_frame(part_id)) == (0, 0, 0)


@pytest.mark.parametrize(
    ("part_id", "expected"),
    [
        ("4032", (-0.0000262815, -0.0000262815, 0)),
        ("93606", (0, 0, 0)),
        ("24299", (0, 0, 0)),
        ("24307", (0.075, 0, 0)),
        ("3941", (-0.0000252455, -0.0000252455, 0)),
    ],
)
def test_source_vertices_and_authored_inspection_align(part_id: str, expected: tuple) -> None:
    frame = ldraw_source_frame(part_id)
    source = source_vertices(frame.ldraw_id)
    source_local = np.asarray([ldraw_to_part_local(tuple(point), frame) for point in source])
    asset = load_part_geometry(part_id)
    assert asset is not None
    authored = np.asarray(asset.positions).reshape(-1, 3)
    assert visual_offset(part_id) == pytest.approx(expected, abs=1e-12)
    np.testing.assert_allclose(source_local.min(axis=0), expected, atol=1e-12)
    # The importer rounds each rebased coordinate to six decimal places.
    np.testing.assert_allclose(authored + expected, source_local, atol=5.01e-7, rtol=0)
    for angle in (0, 90, 180, 270):
        placement = BrickPlacement(PART_BY_ID[part_id], GridPosition(3, 4, 2), angle, "black")
        x, y, z = source_local.T
        length, width = PART_BY_ID[part_id].length_studs, PART_BY_ID[part_id].width_studs
        rx, ry = {
            0: (x, y),
            90: (y, length - x),
            180: (length - x, width - y),
            270: (width - y, x),
        }[angle]
        world = np.column_stack(((rx + 3) * 8, (ry + 4) * 8, (z + 2) * 3.2))
        for mesh in (authentic_mesh((placement,)), part_triangles((placement,), 10000)[0]):
            np.testing.assert_allclose(mesh.reshape(-1, 3), world, atol=4.01e-6, rtol=0)
