"""Cross-format source-vertex parity for longer rectangular stock."""

from pathlib import Path

import pytest
import trimesh

from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from scripts.export_canonical_glb import readback as glb_readback
from scripts.export_canonical_ldraw import readback as ldraw_readback


@pytest.mark.parametrize("part", ("3009", "3008", "2456", "3007", "3666", "3460", "3795", "3034"))
def test_all_quarter_turns_in_authored_exports(part: str, tmp_path: Path) -> None:
    poses = [
        {"partId": part, "position": [2, 3, 4], "rotation": turn, "colour": "black"}
        for turn in (0, 90, 180, 270)
    ]
    artifact = adapt_experimental_poses(poses, "a" * 64)
    ldraw = canonical_ldraw_export(artifact)
    assert ldraw_readback(artifact, ldraw)["type1Count"] == 4
    path = tmp_path / "fixture.glb"
    path.write_bytes(canonical_glb_export(artifact))
    scene = trimesh.load(path, file_type="glb", force="scene", process=False)
    report, _ = glb_readback(artifact, scene, ldraw)
    assert report["placementCount"] == report["nodeCount"] == 4
    assert report["geometryCount"] == 1
