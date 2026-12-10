"""GLB file readback and independent canonical geometry controls."""

import copy
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion import v8_inspection
from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from scripts.export_canonical_glb import main, readback
from scripts.export_canonical_ldraw import expanded_fixture, fixture
from scripts.export_canonical_ldraw import readback as ldraw_readback


def load_glb(path: Path, content: bytes) -> trimesh.Scene:
    path.write_bytes(content)
    return trimesh.load(path, file_type="glb", force="scene", process=False)


def single(part: str) -> dict:
    return adapt_experimental_poses(
        [{"partId": part, "position": [2, 3, 4], "rotation": 0, "colour": "black"}],
        "a" * 64,
    )


def test_fixture_actual_file_scene_and_bounds(tmp_path: Path) -> None:
    artifact = fixture()
    data = canonical_glb_export(artifact)
    scene = load_glb(tmp_path / "fixture.glb", data)
    report, instances = readback(artifact, scene)
    assert report["placementCount"] == report["nodeCount"] == 36
    assert report["geometryCount"] == 9
    assert len(instances) == 36
    assert report["maxVertexErrorMeters"] < 3e-8
    np.testing.assert_allclose(
        report["boundsMeters"], [[0.016, 0.0128, -0.176], [0.36, 0.024, -0.024]], atol=3e-8
    )
    assert canonical_glb_export(artifact) == data


@pytest.mark.parametrize(
    ("part", "expected"),
    [
        ("4286", (0.016, 0.0144, -0.032)),
        ("3040b", (0.016, 0.0144, -0.032)),
        ("54200", (0.016, 0.0144, -0.032)),
        ("3039", (0.016, 0.0144, -0.040)),
        ("3298", (0.016, 0.0144, -0.040)),
        ("11477", (0.032, 0.016, -0.032)),
    ],
)
def test_source_landmarks_at_nonzero_anchor(part: str, expected: tuple, tmp_path: Path) -> None:
    # Literal source points: 4286=(10,20,-50), 3040b=(10,20,-30),
    # 54200=(10,-4,-10), 3039=(20,20,-30), 3298=(20,20,-50),
    # 11477=(10,-8,20) from its pinned subpart.
    scene = load_glb(tmp_path / f"{part}.glb", canonical_glb_export(single(part)))
    transform, name = scene.graph["placement_000000"]
    actual = scene.geometry[name].vertices @ transform[:3, :3].T + transform[:3, 3]
    assert np.min(np.max(np.abs(actual - expected), axis=1)) < 3e-8
    readback(single(part), scene)


@pytest.mark.parametrize("damage", ["translation", "scale", "colour", "geometry", "winding"])
def test_readback_rejects_corrupted_glb(tmp_path: Path, damage: str) -> None:
    artifact = single("3039")
    scene = load_glb(tmp_path / "before.glb", canonical_glb_export(artifact))
    transform, name = scene.graph["placement_000000"]
    mesh = scene.geometry[name]
    if damage in {"translation", "scale"}:
        transform = transform.copy()
        if damage == "translation":
            transform[0, 3] += 0.01
        else:
            transform[:3, :3] *= 2
        scene.graph.update(frame_to="placement_000000", matrix=transform, geometry=name)
    elif damage == "colour":
        mesh.visual.material.baseColorFactor = [255, 0, 0, 255]
    elif damage == "geometry":
        mesh.vertices[0, 0] += 0.01
    else:
        mesh.faces[0] = mesh.faces[0, ::-1]
    corrupted = load_glb(tmp_path / f"{damage}.glb", scene.export(file_type="glb"))
    with pytest.raises(ValueError, match="geometry|material|winding"):
        readback(artifact, corrupted)


@pytest.mark.parametrize("part", ["15068", "41769", "41770", "50950"])
def test_representation_and_unsupported_parts_fail(part: str) -> None:
    artifact = single("3039")
    for marker in (None, "unknown"):
        changed = copy.deepcopy(artifact)
        changed["metadata"]["placementRepresentation"] = marker
        with pytest.raises(ValueError, match="representation"):
            canonical_glb_export(changed)
    with pytest.raises(ValueError, match="Unreviewed"):
        canonical_glb_export(single(part))


def test_runner_refuses_existing_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_text("unchanged", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["export_canonical_glb", str(output), "--fixture"])
    with pytest.raises(FileExistsError):
        main()
    assert sentinel.read_text(encoding="utf-8") == "unchanged"


def test_expanded_fixture_actual_files_and_offset_corruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    artifact = expanded_fixture()
    ldraw = canonical_ldraw_export(artifact)
    ldraw_path = tmp_path / "coordinate-fixture.ldr"
    ldraw_path.write_text(ldraw, encoding="utf-8")
    scene = load_glb(tmp_path / "coordinate-fixture.glb", canonical_glb_export(artifact))
    assert ldraw_readback(artifact, ldraw_path.read_text(encoding="utf-8"))["type1Count"] == 16
    report, _ = readback(artifact, scene, ldraw)
    assert report["placementCount"] == report["nodeCount"] == 16
    assert report["geometryCount"] == 4
    assert report["maxVertexErrorMeters"] < 3e-8
    assert report["maxLdrawDifferenceMeters"] < 3e-8
    with pytest.raises(ValueError, match="Source or colour"):
        ldraw_readback(artifact, ldraw.replace("4032a.dat", "4032.dat", 1))
    with pytest.raises(ValueError, match="Source or colour"):
        ldraw_readback(artifact, ldraw.replace("24299.dat", "24307.dat", 1))
    with pytest.raises(ValueError, match="record count"):
        ldraw_readback(artifact, "\n".join(ldraw.splitlines()[:-1]))
    original = v8_inspection.visual_offset
    monkeypatch.setattr(
        v8_inspection, "visual_offset", lambda key: (0, 0, 0) if key == "24307" else original(key)
    )
    bad = load_glb(tmp_path / "missing-offset.glb", canonical_glb_export(artifact))
    with pytest.raises(ValueError, match="source geometry"):
        readback(artifact, bad)
    transform, name = scene.graph["placement_000013"]
    transform = transform.copy()
    # Shift the 90-degree placement by the unrotated offset in world X instead.
    transform[:3, 3] += (0.0006, 0, -0.0006)
    scene.graph.update(frame_to="placement_000013", matrix=transform, geometry=name)
    with pytest.raises(ValueError, match="source geometry"):
        readback(artifact, scene)
