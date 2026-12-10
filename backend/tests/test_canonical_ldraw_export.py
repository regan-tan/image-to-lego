"""Offline LDraw records and pinned-source geometry, independent of the writer."""

import copy
from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion import v8_outputs
from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.part_coordinates import ldraw_source_frame
from app.conversion.v8_outputs import canonical_ldraw_export
from app.conversion.v88_migration import raw_triangles
from scripts.export_canonical_ldraw import LIBRARY, fixture, readback


def artifact(part: str, angle: int = 0) -> dict:
    return adapt_experimental_poses(
        [{"partId": part, "position": [2, 3, 4], "rotation": angle, "colour": "black"}],
        "a" * 64,
    )


@pytest.mark.parametrize(
    ("angle", "expected"),
    [
        (0, "1 0 70 -56 80 0 0 1 0 1 0 1 0 0 3039.dat"),
        (90, "1 0 60 -56 70 1 0 0 0 1 0 0 0 -1 3039.dat"),
        (180, "1 0 50 -56 80 0 0 -1 0 1 0 -1 0 0 3039.dat"),
        (270, "1 0 60 -56 90 -1 0 0 0 1 0 0 0 1 3039.dat"),
    ],
)
def test_3039_exact_source_pose_all_turns(angle: int, expected: str) -> None:
    text = canonical_ldraw_export(artifact("3039", angle))
    assert text.splitlines()[-1] == expected
    row = text.splitlines()[-1].split()
    matrix = np.array([int(v) for v in row[5:14]]).reshape(3, 3)
    assert round(np.linalg.det(matrix)) == -1
    np.testing.assert_array_equal(matrix @ matrix.T, np.eye(3))
    assert readback(artifact("3039", angle), text)["type1Count"] == 1


def test_3039_sloping_face_landmarks_set_direction_and_physical_scale() -> None:
    # Authored 3039.dat roof quad: raw (20,20,-30) low and (20,0,-10) high.
    row = canonical_ldraw_export(artifact("3039")).splitlines()[-1].split()
    matrix = np.array([int(v) for v in row[5:14]]).reshape(3, 3)
    translation = np.array([int(v) for v in row[2:5]])
    np.testing.assert_array_equal(matrix @ [20, 20, -30] + translation, [40, -36, 100])
    np.testing.assert_array_equal(matrix @ [20, 0, -10] + translation, [60, -56, 100])
    assert np.linalg.norm(matrix @ [20, 0, -10] - matrix @ [20, 20, -30]) == pytest.approx(
        np.sqrt(800)
    )


@pytest.mark.parametrize("part", ["4286", "3040b", "11477", "54200", "3039", "3298", "93606"])
def test_reflected_width_surface_samples_match_source(part: str) -> None:
    triangles = raw_triangles(LIBRARY, part)
    mesh = trimesh.Trimesh(
        vertices=triangles.reshape(-1, 3),
        faces=np.arange(triangles.size // 3).reshape(-1, 3),
        process=False,
    )
    reflected = triangles.copy()
    reflected[:, :, 0] *= -1
    samples = np.concatenate(
        (reflected.mean(axis=1), reflected[:, 0, :], (reflected[:, 0, :] + reflected[:, 1, :]) / 2)
    )
    for start in range(0, len(samples), 100):
        _, distances, _ = trimesh.proximity.closest_point_naive(mesh, samples[start : start + 100])
        assert float(np.max(distances)) < 1e-8


def test_fixture_readback_detects_pose_and_identity_changes(tmp_path: Path) -> None:
    source = fixture()
    text = canonical_ldraw_export(source)
    path = tmp_path / "fixture.ldr"
    path.write_text(text, encoding="utf-8")
    report = readback(source, path.read_text(encoding="utf-8"))
    assert report["type1Count"] == 36
    assert report["maxVertexErrorLdu"] < 1e-8
    assert "3023b.dat" in text
    assert canonical_ldraw_export(source) == text
    with pytest.raises(ValueError, match="geometry mismatch"):
        readback(source, text.replace("1 15 80 -56 80", "1 15 81 -56 80", 1))
    with pytest.raises(ValueError, match="Source or colour"):
        readback(source, text.replace("3023b.dat", "3023.dat", 1))
    with pytest.raises(ValueError, match="record count"):
        readback(source, "\n".join(text.splitlines()[:-1]))


@pytest.mark.parametrize(
    "part",
    ["3002", "3003", "3004", "3005", "3010", "3021", "3022", "3024", "3622", "3623", "3710"],
)
def test_other_duck_source_frames_at_nonzero_anchor(part: str) -> None:
    source = artifact(part, 270)
    assert readback(source, canonical_ldraw_export(source))["type1Count"] == 1


@pytest.mark.parametrize("part", ["15068", "41769", "41770", "50950"])
def test_unreviewed_specialised_identity_is_rejected(part: str) -> None:
    with pytest.raises(ValueError, match="Unreviewed"):
        canonical_ldraw_export(artifact(part))


def test_representation_and_metadata_are_explicit() -> None:
    source = artifact("3023")
    assert canonical_ldraw_export(source).splitlines()[-1].endswith("3023b.dat")
    for marker in (None, "future-version"):
        changed = copy.deepcopy(source)
        changed["metadata"]["placementRepresentation"] = marker
        with pytest.raises(ValueError, match="representation"):
            canonical_ldraw_export(changed)
    changed = copy.deepcopy(source)
    changed["placements"][0]["colorId"] = "ldraw:15"
    with pytest.raises(ValueError, match="colour"):
        canonical_ldraw_export(changed)
    changed = copy.deepcopy(source)
    changed["placements"][0]["ldrawId"] = "3023"
    with pytest.raises(ValueError, match="catalogue metadata"):
        canonical_ldraw_export(changed)


def test_missing_source_frame_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    frames = dict(v8_outputs.LDRAW_SOURCE_FRAME_BY_PART_ID)
    del frames["3039"]
    monkeypatch.setattr(v8_outputs, "LDRAW_SOURCE_FRAME_BY_PART_ID", frames)
    with pytest.raises(ValueError, match="source frame"):
        canonical_ldraw_export(artifact("3039"))


@pytest.mark.parametrize(
    ("part", "source", "origin"),
    [
        ("3001", "3001", (2, 1, 3)),
        ("3002", "3002", (1.5, 1, 3)),
        ("3003", "3003", (1, 1, 3)),
        ("3004", "3004", (1, 0.5, 3)),
        ("3005", "3005", (0.5, 0.5, 3)),
        ("3010", "3010", (2, 0.5, 3)),
        ("3020", "3020", (2, 1, 1)),
        ("3021", "3021", (1.5, 1, 1)),
        ("3022", "3022", (1, 1, 1)),
        ("3023", "3023b", (1, 0.5, 1)),
        ("3024", "3024", (0.5, 0.5, 1)),
        ("3622", "3622", (1.5, 0.5, 3)),
        ("3623", "3623", (1.5, 0.5, 1)),
        ("3710", "3710", (2, 0.5, 1)),
    ],
)
def test_duck_rectangular_source_frames_against_pinned_vertices(
    part: str, source: str, origin: tuple[float, float, float]
) -> None:
    frame = ldraw_source_frame(part)
    assert (frame.ldraw_id, frame.long_axis, frame.ldraw_origin_in_part_local) == (
        source,
        "x",
        origin,
    )
    vertices = raw_triangles(LIBRARY, source).reshape(-1, 3)
    local = np.column_stack((vertices[:, 0] / 20, vertices[:, 2] / 20, -vertices[:, 1] / 8))
    np.testing.assert_allclose(local.min(axis=0) + origin, [0, 0, 0], atol=1e-6)
