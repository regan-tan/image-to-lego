"""One handed frame for the 41769/41770 outline, mesh, connectors and GLB export."""

import json
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion import core, v8_inspection
from app.conversion.connector_evidence import (
    CanonicalDirection,
    ConnectorFeatureKind,
    extract_connector_evidence,
)
from app.conversion.m12a_wedge_mechanics import (
    contains_body_point,
    underside_receiver_coordinates,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import (
    LDRAW_SOURCE_FRAME_BY_PART_ID,
    PartLocalFrame,
    ldraw_source_frame,
    ldraw_to_part_local,
    rotate_part_local,
)
from app.conversion.part_geometry import ASSET_DIRECTORY, load_part_geometry
from app.conversion.physical_geometry import (
    SUBDIVISIONS_PER_PLATE,
    SUBDIVISIONS_PER_STUD,
    physical_microcells,
)
from app.conversion.v88_pose import LDRAW_Z_TO_LOCAL, determinant
from app.conversion.wedge_41769_41770 import transformed_footprint
from tests.test_part_geometry import SOURCE_DIRECTORY

ANGLES = (0, 90, 180, 270)
WEDGE_FRAME = PartLocalFrame(4, 2, 1)
GLB_METERS_PER_UNIT = np.array((0.008, 0.0032, 0.008))
# Read off the LDraw bodies: the narrow end is one stud wide and sits at LDraw z=-40.
# The right wedge keeps its straight edge at LDraw x=+20 and the left one at x=-20.
EXPECTED_OUTLINES = {
    "41769": {(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 1.0)},
    "41770": {(0.0, 1.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)},
}


def _mapping_determinant(part_id: str) -> float:
    frame = ldraw_source_frame(part_id)
    origin = np.array(ldraw_to_part_local((0.0, 0.0, 0.0), frame))
    columns = [np.array(ldraw_to_part_local(tuple(axis), frame)) - origin for axis in np.eye(3)]
    return float(np.linalg.det(np.array(columns).T))


def _body_vertices(part_id: str) -> np.ndarray:
    geometry = load_part_geometry(part_id)
    assert geometry is not None
    vertices = np.asarray(geometry.positions).reshape(-1, 3)
    return vertices[vertices[:, 2] <= 1.0 + 1e-6]


def _corners(vertices: np.ndarray) -> set[tuple[float, float]]:
    ends = (vertices[np.isclose(vertices[:, 0], x)] for x in (0.0, 4.0))
    return {
        (round(float(end[0, 0]), 3), round(float(width), 3))
        for end in ends
        for width in (end[:, 1].min(), end[:, 1].max())
    }


@pytest.mark.parametrize("part_id", ("41769", "41770"))
def test_wedge_source_mapping_keeps_the_real_handedness(part_id: str) -> None:
    assert _mapping_determinant(part_id) > 0
    assert ldraw_source_frame(part_id).preserves_handedness
    # The physical-pose basis is a separately written right-handed mapping.
    assert determinant(LDRAW_Z_TO_LOCAL) == 1
    point = np.array((7.0, -3.0, 11.0))
    expected = np.array(LDRAW_Z_TO_LOCAL) @ point / (20, 20, 8) + (2, 1, 1)
    assert ldraw_to_part_local(tuple(point), ldraw_source_frame(part_id)) == pytest.approx(expected)


def test_every_remaining_reflected_source_is_symmetric_across_its_width() -> None:
    reflected = {
        part_id
        for part_id, frame in LDRAW_SOURCE_FRAME_BY_PART_ID.items()
        if not frame.preserves_handedness
    }
    assert reflected == {"4286", "11477", "3040b"}
    for part_id in LDRAW_SOURCE_FRAME_BY_PART_ID:
        assert (_mapping_determinant(part_id) < 0) == (part_id in reflected)
    for part_id in reflected:
        body = np.unique(_visual_triangle_corners(part_id), axis=0)
        mirrored = np.unique(body * (1, -1, 1) + (0, PART_BY_ID[part_id].width_studs, 0), axis=0)
        # Both nearest-vertex directions, in studs. LDraw rounds to about 0.001 stud.
        for left, right in ((body, mirrored), (mirrored, body)):
            distances = np.linalg.norm(left[:, None] - right[None], axis=2).min(axis=1)
            assert distances.max() < 2e-3


def _visual_triangle_corners(part_id: str) -> np.ndarray:
    geometry = load_part_geometry(part_id)
    assert geometry is not None
    return np.asarray(geometry.positions).reshape(-1, 3)


@pytest.mark.parametrize("part_id", ("41769", "41770"))
def test_outline_and_mesh_describe_the_same_handed_body(part_id: str) -> None:
    assert set(transformed_footprint(part_id, 0, 0, 0)) == EXPECTED_OUTLINES[part_id]
    assert _corners(_body_vertices(part_id)) == EXPECTED_OUTLINES[part_id]


def test_no_quarter_turn_makes_one_wedge_into_the_other() -> None:
    def shape(part_id: str, angle: int) -> set[tuple[float, float]]:
        return {(round(x, 6), round(y, 6)) for x, y in transformed_footprint(part_id, 0, 0, angle)}

    assert all(shape("41769", 0) != shape("41770", angle) for angle in ANGLES)
    assert {(x, 2.0 - y) for x, y in shape("41769", 0)} == shape("41770", 0)


@pytest.mark.parametrize("part_id", ("41769", "41770"))
@pytest.mark.parametrize("angle", ANGLES)
def test_outline_mesh_and_collision_body_rotate_together(part_id: str, angle: int) -> None:
    outline = np.array(transformed_footprint(part_id, 5, 7, angle))
    mesh = {
        tuple(np.round(rotate_part_local((x, y, 0.0), WEDGE_FRAME, angle)[:2], 6) + (5, 7))
        for x, y in _corners(_body_vertices(part_id))
    }
    assert mesh == {tuple(corner) for corner in outline}

    placement = core.BrickPlacement(PART_BY_ID[part_id], core.GridPosition(5, 7, 0), angle)
    cells = np.array([(x, y) for x, y, _ in physical_microcells(placement)])
    centres = (cells + 0.5) / SUBDIVISIONS_PER_STUD
    edges = np.roll(outline, -1, axis=0) - outline
    offsets = centres[:, None] - outline[None]
    side = edges[None, :, 0] * offsets[:, :, 1] - edges[None, :, 1] * offsets[:, :, 0]
    assert ((side >= -1e-9).all(axis=1) | (side <= 1e-9).all(axis=1)).all()
    volume = len(cells) / SUBDIVISIONS_PER_STUD**2 / SUBDIVISIONS_PER_PLATE
    assert volume == pytest.approx(6.0, abs=0.25)


@pytest.mark.parametrize("angle", ANGLES)
def test_every_41769_connector_lies_inside_its_body(angle: int) -> None:
    wedge = core.BrickPlacement(PART_BY_ID["41769"], core.GridPosition(3, 4, 0), angle)
    receivers = underside_receiver_coordinates(wedge)
    studs = [
        rotate_part_local(evidence.canonical_coordinate, WEDGE_FRAME, angle)
        for evidence in _male_studs("41769")
    ]
    assert len(receivers) == 5
    assert len(studs) == 4
    for x, y, _ in receivers:
        assert contains_body_point(wedge, (x, y, 0.5))
    for x, y, _ in studs:
        assert contains_body_point(wedge, (x + 3, y + 4, 0.5))


def _male_studs(part_id: str):
    return [
        evidence
        for evidence in extract_connector_evidence(
            SOURCE_DIRECTORY,
            part_id=part_id,
            source_file=f"{part_id}a.dat",
            source_frame=ldraw_source_frame(part_id),
            part_family="wedge_plate",
        )
        if evidence.feature_kind == ConnectorFeatureKind.MALE_STUD
    ]


@pytest.mark.parametrize("part_id", ("41769", "41770"))
def test_sideways_connector_direction_uses_the_same_mapping_as_points(
    tmp_path: Path, part_id: str
) -> None:
    # The real wedges have only vertical connectors, so turn one stud to face LDraw +x.
    (tmp_path / "parts").mkdir()
    (tmp_path / "p").mkdir()
    (tmp_path / "p/stud.dat").write_text("0 Stud\n")
    (tmp_path / "parts/root.dat").write_text("1 16 0 0 0 0 -1 0 1 0 0 0 0 1 stud.dat\n")
    frame = ldraw_source_frame(part_id)
    (stud,) = extract_connector_evidence(
        tmp_path,
        part_id=part_id,
        source_file="root.dat",
        source_frame=frame,
        part_family="wedge_plate",
    )
    origin, ahead = (ldraw_to_part_local((x, 0.0, 0.0), frame) for x in (0.0, 20.0))
    assert np.subtract(ahead, origin) == pytest.approx((0, -1, 0))
    assert stud.direction == CanonicalDirection.NEGATIVE_Y


@pytest.mark.parametrize(("part_id", "row"), (("41769", 0.5), ("41770", 1.5)))
def test_source_studs_sit_on_the_straight_edge_and_match_the_mesh(part_id: str, row: float) -> None:
    studs = {evidence.canonical_coordinate for evidence in _male_studs(part_id)}
    assert studs == {(x + 0.5, row, 1.0) for x in range(4)}
    geometry = load_part_geometry(part_id)
    assert geometry is not None
    vertices = np.asarray(geometry.positions).reshape(-1, 3)
    stud_tops = vertices[vertices[:, 2] > 1.4]
    assert (stud_tops[:, 1].min() + stud_tops[:, 1].max()) / 2 == pytest.approx(row, abs=1e-3)


@pytest.mark.parametrize("part_id", ("41769", "41770"))
@pytest.mark.parametrize("angle", ANGLES)
def test_glb_export_keeps_wedge_outline_and_outward_winding(
    monkeypatch: pytest.MonkeyPatch, part_id: str, angle: int
) -> None:
    # Both parts stay unreviewed for export. Bypass that gate to test only the mesh path.
    monkeypatch.setattr(v8_inspection, "canonical_ldraw_export", lambda _: "")
    placement = {
        "partId": part_id,
        "color": "black",
        "orientationDegrees": angle,
        "position": {"x": 5, "y": 7, "z": 2},
    }
    glb = v8_inspection.canonical_glb_export({"placements": [placement]})
    scene = trimesh.load(BytesIO(glb), file_type="glb", process=False)
    mesh = scene.to_geometry()
    # glTF is (x, up, -y), itself a proper rotation of the application grid.
    x, up, minus_y = (np.asarray(mesh.vertices) / GLB_METERS_PER_UNIT).T
    body = up <= 3.0 + 1e-4
    exported = np.column_stack((x, -minus_y))[body]
    for corner in transformed_footprint(part_id, 5, 7, angle):
        assert np.linalg.norm(exported - corner, axis=1).min() < 1e-3
    # Outward-facing triangles enclose positive signed volume, a reflection negates it.
    assert mesh.volume > 0


@pytest.mark.parametrize("part_id", ("41769", "41770"))
def test_wedges_remain_disabled_and_unreviewed_for_export(part_id: str) -> None:
    part = PART_BY_ID[part_id]
    assert not part.fitter_enabled
    assert part_id not in {enabled.part_id for enabled in core.BRICK_CATALOGUE}
    asset = json.loads((ASSET_DIRECTORY / f"{part_id}.json").read_text())
    assert asset["source"]["file"] == f"parts/{part_id}a.dat"
