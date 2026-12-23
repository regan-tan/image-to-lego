from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

import pytest

from app.conversion.ldraw_importer import referenced_source_files
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import (
    PartLocalFrame,
    ldraw_source_frame,
    ldraw_to_part_local,
    rotate_part_local,
)


def test_3037_source_closure_and_asset_match_manifest() -> None:
    root = Path(__file__).parents[2]
    source = root / "part_geometry/ldraw_source"
    manifest_path = root / "part_geometry/milestone-12b1a2-3037-provenance.json"
    manifest = json.loads(manifest_path.read_text())
    paths = referenced_source_files(source, "3037.dat")
    assert {p.relative_to(source).as_posix() for p in paths} == set(manifest["files"])
    for path in paths:
        record = manifest["files"][path.relative_to(source).as_posix()]
        assert sha256(path.read_bytes()).hexdigest() == record["retainedSha256"]
    asset = root / "backend/app/conversion/part_geometry_assets/3037.json"
    assert sha256(asset.read_bytes()).hexdigest() == manifest["assetSha256"]


@pytest.mark.parametrize(
    ("angle", "low", "high"),
    [
        (0, (4, 0, 0.5), (4, 1, 3)),
        (90, (0, 0, 0.5), (1, 0, 3)),
        (180, (0, 2, 0.5), (0, 1, 3)),
        (270, (2, 4, 0.5), (1, 4, 3)),
    ],
)
def test_3037_authored_slope_landmarks_in_all_turns(
    angle: int, low: tuple[float, ...], high: tuple[float, ...]
) -> None:
    asset_path = Path(__file__).parents[1] / "app/conversion/part_geometry_assets/3037.json"
    asset = json.loads(asset_path.read_text())
    values = asset["positions"]
    vertices = {tuple(values[i : i + 3]) for i in range(0, len(values), 3)}
    frame = ldraw_source_frame("3037")
    low_local = ldraw_to_part_local((40, 20, -30), frame)
    high_local = ldraw_to_part_local((40, 0, -10), frame)
    assert low_local in vertices and high_local in vertices
    assert rotate_part_local(low_local, PartLocalFrame(4, 2, 3), angle) == low
    assert rotate_part_local(high_local, PartLocalFrame(4, 2, 3), angle) == high
    assert asset["bounds"] == {"minimum": [0.0, 0.0, 0.0], "maximum": [4.0, 2.0, 3.5]}
    assert not PART_BY_ID["3037"].fitter_enabled
