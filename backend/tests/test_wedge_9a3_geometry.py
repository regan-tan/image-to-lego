"""Source-only wedge body checks; no connector or fitting admission."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work, geometry, permissions
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import (
    ldraw_source_frame,
    ldraw_to_part_local,
    rotate_part_local,
)
from app.conversion.specialised_reconstruction import Admission
from scripts.run_catalogue_milestone_5a import authentic_mesh

ROOT = Path(__file__).resolve().parents[2]


def inside(key: str, point: np.ndarray) -> bool:
    x, y, z = point
    if not (0 <= y <= 2 and 0 <= z <= 1):
        return False
    if key == "24299":
        return 0 <= x <= min(1.925, 1 + y / 2) + 1e-6
    return max(0.075, 1 - y / 2) - 1e-6 <= x <= 2


@pytest.mark.parametrize("key", ("24299", "24307"))
def test_authored_body_vertices_and_triangles_fit_source_footprint(key: str) -> None:
    asset = json.loads(
        (ROOT / f"backend/app/conversion/part_geometry_assets/{key}.json").read_text()
    )
    vertices = np.asarray(asset["positions"]).reshape(-1, 3) + q.wedge_visual_offset(key)
    assert all(inside(key, point) for point in vertices if point[2] <= 1)
    for triangle in vertices[np.asarray(asset["indices"]).reshape(-1, 3)]:
        if np.all(triangle[:, 2] <= 1):
            assert inside(key, triangle.mean(axis=0))
    assert len(q.wedge_body(key).prisms()) == 3
    assert Admission(frozenset({key})).part_ids == frozenset({key})


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_nonzero_anchor_rotations_and_offset(angle: int) -> None:
    body = q.wedge_body("24307")
    p = BrickPlacement(PART_BY_ID["24307"], GridPosition(3, 4, 2), angle, "black")
    original = body.prisms()
    world = q.wedge_prisms_mm(p)
    for local, transformed in zip(original, world, strict=True):
        for point, actual in zip(local, transformed, strict=True):
            x, y, z = point
            rx, ry = {0: (x, y), 90: (y, 2 - x), 180: (2 - x, 2 - y), 270: (2 - y, x)}[angle]
            assert actual == pytest.approx(((rx + 3) * 8, (ry + 4) * 8, (z + 2) * 3.2))
    landmark = np.array((0.0, 1.85, 1.0)) + q.wedge_visual_offset("24307")
    expected = {
        0: (0.075, 1.85, 1),
        90: (1.85, 1.925, 1),
        180: (1.925, 0.15, 1),
        270: (0.15, 0.075, 1),
    }[angle]
    assert rotate_part_local(tuple(landmark), body.frame, angle) == pytest.approx(expected)
    assert rotate_part_local((0, 1.85, 1), body.frame, angle) != pytest.approx(expected)


def test_absent_diagonal_corners_are_not_solid_boxes() -> None:
    left, right = q.wedge_body("24299"), q.wedge_body("24307")
    tiny = q.QualifiedBody("box", q.PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0]
    missing_right = tiny * (0.1, 0.1, 0.5) + (1.7, 0.1, 0.1)
    missing_left = tiny * (0.1, 0.1, 0.5) + (0.2, 0.1, 0.1)
    assert not any(q._prisms_overlap(p, missing_right) for p in left.prisms())
    assert not any(q._prisms_overlap(p, missing_left) for p in right.prisms())
    assert any(q._prisms_overlap(p, missing_left) for p in left.prisms())
    assert any(q._prisms_overlap(p, missing_right) for p in right.prisms())
    assert (7, 0, 0) not in q.wedge_local_coverage("24299")
    assert (0, 0, 0) not in q.wedge_local_coverage("24307")
    assert (0, 0, 0) in q.wedge_local_coverage("24299")
    assert (7, 0, 0) in q.wedge_local_coverage("24307")


@pytest.mark.parametrize("key", ("24299", "24307"))
def test_invalid_pose_and_exact_catalogue_identity_rejected(key: str) -> None:
    p = BrickPlacement(PART_BY_ID[key], GridPosition(0, 0, 0), 45, "black")
    with pytest.raises(ValueError, match="quarter"):
        q.wedge_prisms_mm(p)
    with pytest.raises(ValueError, match="non-negative"):
        q.wedge_prisms_mm(BrickPlacement(PART_BY_ID[key], GridPosition(-1, 0, 0), 0, "black"))


@pytest.mark.parametrize(("key", "source_x"), (("24299", -10), ("24307", 10)))
def test_source_upper_studs_have_two_expected_centres(key: str, source_x: int) -> None:
    root = (ROOT / f"part_geometry/ldraw_source/parts/{key}.dat").read_text()
    assert f"1 16 {source_x} 0 0 0 0 -1 0 1 0 1 0 0 stug-1x2.dat" in root
    frame = ldraw_source_frame(key)
    assert {ldraw_to_part_local((source_x, 0, z), frame) for z in (-10, 10)} == {
        (0.5 if key == "24299" else 1.5, y, 1) for y in (0.5, 1.5)
    }
    assert {ldraw_to_part_local((source_x, 8, z), frame) for z in (-10, 10)} == {
        (0.5 if key == "24299" else 1.5, y, 0) for y in (0.5, 1.5)
    }


@pytest.mark.parametrize("key", ("24299", "24307"))
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_wedge_receiver_support_and_restricted_pairs(key: str, angle: int) -> None:
    upper = BrickPlacement(PART_BY_ID[key], GridPosition(2, 2, 1), angle, "black")
    receivers = [
        c for c in q.qualification_connectors(upper) if c.interface_kind.value == "stud_receiver"
    ]
    assert len(receivers) == 2
    x, y, _ = receivers[0].coordinate
    lower = BrickPlacement(
        PART_BY_ID["3024"], GridPosition(int(x - 0.5), int(y - 0.5), 0), 0, "black"
    )
    assert q.nominal_contact(lower, upper)
    q.validate_fixture((lower, upper))
    far = BrickPlacement(PART_BY_ID["3024"], GridPosition(0, 0, 0), 0, "black")
    assert not q.nominal_contact(far, upper)
    assert not mixed.nominal_contact(
        BrickPlacement(PART_BY_ID["4032"], GridPosition(2, 2, 0), 0, "yellow"), upper
    )


def test_source_channel_and_stud_dimensions_support_scoped_review() -> None:
    source = (ROOT / "part_geometry/ldraw_source/parts/s/24299s01.dat").read_text()
    stud = (ROOT / "part_geometry/ldraw_source/p/stud.dat").read_text()
    tube = (ROOT / "part_geometry/ldraw_source/p/stud3.dat").read_text()
    assert "1 16 -10 8 0 0 0 -6 0 -5 0 16 0 0 box5.dat" in source
    assert "1 16 -10 3 0 0 0 -1 0 -1.25 0 1 0 0 stud3.dat" in source
    assert "1 16 0 0 0 6 0 0 0 -4 0 0 0 6 4-4cyli.dat" in stud
    assert "1 16 0 -4 0 4 0 0 0 4 0 0 0 4 4-4cyli.dat" in tube


@pytest.mark.parametrize(
    ("angle", "delta"),
    ((0, (0.6, 0, 0)), (90, (0, -0.6, 0)), (180, (-0.6, 0, 0)), (270, (0, 0.6, 0))),
)
def test_authored_mesh_corrects_right_offset_before_rotation(
    angle: int, delta: tuple[float, float, float]
) -> None:
    p = BrickPlacement(PART_BY_ID["24307"], GridPosition(3, 4, 2), angle, "black")
    mesh = authentic_mesh((p,))
    asset = json.loads(
        (ROOT / "backend/app/conversion/part_geometry_assets/24307.json").read_text()
    )
    raw = (
        np.asarray(asset["positions"])
        .reshape(-1, 3)[np.asarray(asset["indices"])]
        .reshape(-1, 3, 3)
    )
    from app.conversion.v8_outputs import placement_triangles_mm

    wrong = placement_triangles_mm(p, raw)
    assert np.allclose(mesh - wrong, delta)


def test_assembly_permissions_and_transaction_rollback() -> None:
    lower = BrickPlacement(PART_BY_ID["3022"], GridPosition(2, 2, 0), 0, "black")
    upper = replace(lower, position=GridPosition(2, 2, 1))
    candidate = BrickPlacement(PART_BY_ID["24299"], GridPosition(2, 2, 1), 0, "black")
    assert q.bodies_overlap(candidate, upper)
    allowed = np.ones((6, 6, 4), bool)
    state = Assembly.build((lower, upper), allowed, frozenset(), 8, Work())
    shape = geometry(candidate)
    denied = allowed.copy()
    denied[2, 2, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        permissions(candidate, shape, denied, frozenset(), Work())
    with pytest.raises(ValueError, match="protected volume"):
        permissions(candidate, shape, allowed, frozenset({(8, 8, 4)}), Work())
    with pytest.raises(ValueError, match="manufactured colour"):
        permissions(replace(candidate, color="yellow"), shape, allowed, frozenset(), Work())
    with pytest.raises(ValueError, match="stud clearance"):
        state.propose(set(), (candidate,), 8, Work())
    assert tuple(state.placements.values()) == (lower, upper)
    narrow = BrickPlacement(PART_BY_ID["3023"], GridPosition(2, 2, 0), 90, "black")
    supported = Assembly.build((narrow, upper), allowed, frozenset(), 8, Work())
    valid = supported.propose({1}, (candidate,), 8, Work())
    valid.audit(8, Work())
