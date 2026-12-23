"""Independent source and material readback for the M12B canonical export admission."""

from pathlib import Path

import numpy as np
import pytest
import trimesh

from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from scripts.export_canonical_glb import TOLERANCE_METERS
from scripts.export_canonical_glb import readback as glb_readback
from scripts.export_canonical_ldraw import readback as ldraw_readback


@pytest.mark.parametrize(
    ("key", "origin", "handedness"),
    [
        ("3037", ((100, -56, 90), (90, -56, 100), (100, -56, 70), (70, -56, 100)), 1),
        ("93273", ((100, -32, 70), (70, -32, 100), (100, -32, 70), (70, -32, 100)), -1),
        ("88930", ((100, -32, 80), (80, -32, 100), (100, -32, 80), (80, -32, 100)), 1),
    ],
)
def test_actual_authored_exports_in_all_quarter_turns(
    key: str, origin: tuple[tuple[int, ...], ...], handedness: int, tmp_path: Path
) -> None:
    poses = [
        {"partId": key, "position": [3, 3, 4], "rotation": turn, "colour": "black"}
        for turn in (0, 90, 180, 270)
    ]
    artifact = adapt_experimental_poses(poses, "a" * 64)
    ldraw_path = tmp_path / "model.ldr"
    ldraw_path.write_text(canonical_ldraw_export(artifact), encoding="utf-8")
    ldraw = ldraw_path.read_text(encoding="utf-8")
    report = ldraw_readback(artifact, ldraw)
    assert report["identities"] == {key: {"count": 4, "source": key}}
    records = [line.split() for line in ldraw.splitlines() if line.startswith("1 ")]
    for row, offset in zip(records, origin, strict=True):
        assert row[1] == "0" and row[14] == f"{key}.dat"
        assert tuple(float(value) for value in row[2:5]) == offset
        basis = np.array(row[5:14], dtype=float).reshape(3, 3)
        assert np.linalg.det(basis) == handedness

    path = tmp_path / "model.glb"
    path.write_bytes(canonical_glb_export(artifact))
    scene = trimesh.load(path, file_type="glb", force="scene", process=False)
    report, instances = glb_readback(artifact, scene, ldraw)
    assert report["nodeCount"] == report["placementCount"] == 4
    assert report["geometryCount"] == 1
    assert report["maxLdrawDifferenceMeters"] <= TOLERANCE_METERS
    assert {(row["partId"], row["colorId"]) for row in instances} == {(key, "ldraw:0")}
    for row in instances:
        matrix, _ = scene.graph[row["node"]]
        assert np.linalg.det(matrix[:3, :3]) == pytest.approx(1)

    # A wrong quarter turn must fail even when the identity and count still agree.
    wrong = adapt_experimental_poses([dict(poses[0], rotation=90), *poses[1:]], "a" * 64)
    with pytest.raises(ValueError, match="Source geometry mismatch"):
        ldraw_readback(wrong, ldraw)
    with pytest.raises(ValueError, match="Incorrect source geometry or transform"):
        glb_readback(wrong, scene, ldraw)
