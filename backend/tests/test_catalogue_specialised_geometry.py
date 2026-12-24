"""Milestone 3A visual qualification; no new body or connector contracts."""

import json
import shutil
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

from app.conversion import core
from app.conversion.colors import LEGO_COLOR_CATALOGUE
from app.conversion.ldraw_importer import import_part_geometry, referenced_source_files
from app.conversion.mechanical_connectors import resolve_part_mechanical_metadata
from app.conversion.part_catalogue import ALL_PARTS, FITTER_PARTS, PART_BY_ID
from app.conversion.part_coordinates import (
    LDRAW_SOURCE_FRAME_BY_PART_ID,
    PartLocalFrame,
    ldraw_source_frame,
    ldraw_to_part_local,
    part_local_to_ldraw,
    rotate_part_local,
)
from app.conversion.part_geometry import ASSET_DIRECTORY, load_part_geometry
from app.conversion.physical_geometry import local_physical_geometry
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "part_geometry/ldraw_source"
BEFORE = json.loads(
    (Path(__file__).parent / "fixtures/catalogue_milestone_3a_before.json").read_text()
)
EVIDENCE = json.loads((ROOT / "part_geometry/milestone-3a-provenance.json").read_text())
NEW_IDS = ("54200", "3039", "3298", "50950")
M12_IDS = ("3009", "3008", "2456", "3007", "3666", "3460", "3795", "3034")
M12B_IDS = ("3037", "93273", "88930")
M12C_IDS = (
    "3070b",
    "6141",
    "3062b",
    "30357",
    "43722",
    "43723",
    "3068b",
    "3069b",
    "14769",
    "3063b",
    "3747b",
    "60474",
    "98138",
)
M12C_SOURCES = json.loads((ROOT / "part_geometry/milestone-12c2-provenance.json").read_text())
M12C3_SOURCES = json.loads((ROOT / "part_geometry/milestone-12c3-provenance.json").read_text())
M12C4_SOURCES = json.loads((ROOT / "part_geometry/milestone-12c4-provenance.json").read_text())
M12C5_SOURCES = json.loads((ROOT / "part_geometry/milestone-12c5-provenance.json").read_text())
M12B_SOURCES = json.loads(
    (ROOT / "part_geometry/milestone-12b1a2-3037-provenance.json").read_text()
)
M12B1B_SOURCES = json.loads(
    (ROOT / "part_geometry/milestone-12b1b-93273-provenance.json").read_text()
)
M12B1B_88930_SOURCES = json.loads(
    (ROOT / "part_geometry/milestone-12b1b-88930-provenance.json").read_text()
)
M12_SOURCES = json.loads((ROOT / "part_geometry/milestone-12a1-source-manifest.json").read_text())
M9_IDS = ("93606", "24299", "24307", "3941", "4032")
M9_SOURCES = {
    "p/1-4chrd.dat",
    "p/3-16tndis.dat",
    "p/3-4cyli.dat",
    "p/3-4disc.dat",
    "p/3-4edge.dat",
    "p/4-4cylo.dat",
    "p/4-4ndis.dat",
    "p/4-4ring1.dat",
    "p/48/1-12chrd.dat",
    "p/48/1-12cyli.dat",
    "p/48/1-12edge.dat",
    "p/axl5ho10.dat",
    "p/axl5hol8.dat",
    "p/axl5hol9.dat",
    "p/axlehol2.dat",
    "p/axlehol3.dat",
    "p/axlehole.dat",
    "p/box5-4a.dat",
    "p/stud10.dat",
    "p/stug10-2x2.dat",
    "parts/24299.dat",
    "parts/24307.dat",
    "parts/3941.dat",
    "parts/4032a.dat",
    "parts/93606.dat",
    "parts/s/24299s01.dat",
    "parts/s/3941s01.dat",
    "parts/s/4032s01.dat",
    "parts/s/51739s01.dat",
    "parts/s/93606s01.dat",
}


def test_historical_records_frames_colours_order_and_source_bytes_are_preserved() -> None:
    current = json.loads(json.dumps([asdict(p) for p in ALL_PARTS], default=sorted))
    old_ids = [p["part_id"] for p in BEFORE["allParts"]]
    assert [p for p in current if p["part_id"] in old_ids] == BEFORE["allParts"]
    assert set(old_ids) | set(NEW_IDS) | set(M9_IDS) | set(M12_IDS) | set(M12B_IDS) | set(
        M12C_IDS
    ) == {p.part_id for p in ALL_PARTS}
    assert [p.part_id for p in FITTER_PARTS] == BEFORE["fitterIds"]
    for key, frame in BEFORE["frames"].items():
        assert json.loads(json.dumps(asdict(ldraw_source_frame(key)))) == frame
    assert set(BEFORE["frames"]) | set(NEW_IDS) | set(M9_IDS) | set(M12_IDS) | set(M12B_IDS) | set(
        M12C_IDS
    ) == set(LDRAW_SOURCE_FRAME_BY_PART_ID)
    for name, digest in BEFORE["hashes"].items():
        assert sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    assert set(old_ids) | set(NEW_IDS) | set(M9_IDS) | set(M12_IDS) | set(M12B_IDS) | set(
        M12C_IDS
    ) == {p.stem for p in ASSET_DIRECTORY.glob("*.json")}
    old_sources = {name for name in BEFORE["hashes"] if name.startswith("part_geometry/")}
    new_sources = {
        "part_geometry/ldraw_source/" + name
        for record in EVIDENCE["parts"].values()
        for name in record["sources"]
    }
    assert old_sources | new_sources | {"part_geometry/ldraw_source/" + p for p in M9_SOURCES} | {
        "part_geometry/ldraw_source/" + p
        for record in M12_SOURCES["parts"].values()
        for p in record["sources"]
    } | {"part_geometry/ldraw_source/" + p for p in M12B_SOURCES["files"]} | {
        "part_geometry/ldraw_source/" + p for p in M12B1B_SOURCES["files"]
    } | {"part_geometry/ldraw_source/" + p for p in M12B1B_88930_SOURCES["files"]} | {
        "part_geometry/ldraw_source/" + p
        for manifest in (M12C_SOURCES, M12C3_SOURCES, M12C4_SOURCES, M12C5_SOURCES)
        for record in manifest["parts"].values()
        for p in record["files"]
    } == {p.relative_to(ROOT).as_posix() for p in SOURCE.rglob("*.dat")}


@pytest.mark.parametrize("key", NEW_IDS)
def test_exact_source_closure_reproduces_asset_without_other_library_files(
    key: str, tmp_path: Path
) -> None:
    evidence = EVIDENCE["parts"][key]
    paths = referenced_source_files(SOURCE, key + ".dat")
    assert {p.relative_to(SOURCE).as_posix() for p in paths} == set(evidence["sources"])
    for path in paths:
        relative = path.relative_to(SOURCE)
        assert (
            sha256(path.read_bytes()).hexdigest()
            == evidence["sources"][relative.as_posix()]["sha256"]
        )
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    generated = import_part_geometry(
        tmp_path, source_file=key + ".dat", source_frame=ldraw_source_frame(key)
    )
    assert generated.to_json_bytes() == (ASSET_DIRECTORY / (key + ".json")).read_bytes()
    assert sha256(generated.to_json_bytes()).hexdigest() == evidence["assetSha256"]
    assert len(generated.indices) // 3 == evidence["triangles"]


@pytest.mark.parametrize(
    ("key", "dimensions", "bounds", "toe", "roof"),
    [
        ("54200", (1, 1, 2), (1, 1, 1.95), (-10, -4, -10), (8, -15.6, 9.3333)),
        ("3039", (2, 2, 3), (2, 2, 3.5), (20, 20, -30), (20, 0, -10)),
        ("3298", (3, 2, 3), (3, 2, 3.5), (20, 20, -50), (20, 0, -10)),
        ("50950", (3, 1, 3), (3, 1, 3), (-10, 20, -30), (-10, 0, 30)),
    ],
)
def test_source_landmarks_and_asymmetric_visual_rotations(
    key: str,
    dimensions: tuple[int, int, int],
    bounds: tuple[float, float, float],
    toe: tuple[float, float, float],
    roof: tuple[float, float, float],
) -> None:
    part = PART_BY_ID[key]
    assert (part.length_studs, part.width_studs, part.height_plates) == dimensions
    assert (part.ldraw_id, part.bricklink_id, part.geometry_asset) == (key, key, key)
    geometry = load_part_geometry(key)
    assert geometry is not None
    assert geometry.maximum == bounds
    frame = ldraw_source_frame(key)
    assert frame.long_axis == "z"
    points = np.array(geometry.positions).reshape(-1, 3)
    low = ldraw_to_part_local(toe, frame)
    high = ldraw_to_part_local(roof, frame)
    assert high[0] > low[0] and high[2] > low[2]
    for source, local in ((toe, low), (roof, high)):
        assert np.any(np.all(np.isclose(points, local, atol=1e-6), axis=1))
        assert part_local_to_ldraw(local, frame) == pytest.approx(source)
    length, width, _ = dimensions
    placement_frame = PartLocalFrame(*dimensions)
    x, y, z = high
    expected_roofs = [(x, y, z), (y, length - x, z), (length - x, width - y, z), (width - y, x, z)]
    for angle, expected in zip((0, 90, 180, 270), expected_roofs, strict=True):
        rotated = np.array([rotate_part_local(tuple(p), placement_frame, angle) for p in points])
        assert rotate_part_local(high, placement_frame, angle) == pytest.approx(expected)
        assert np.any(np.all(np.isclose(rotated, expected, atol=1e-6), axis=1))
        assert rotated.min(axis=0) == pytest.approx((0, 0, 0))
        assert rotated.max(axis=0) == pytest.approx(
            (bounds[1], bounds[0], bounds[2]) if angle in (90, 270) else bounds
        )
    assert {tuple(p) for p in points} != {
        rotate_part_local(tuple(p), placement_frame, 180) for p in points
    }


@pytest.mark.parametrize("key", NEW_IDS)
def test_manufactured_colours_use_only_known_list_and_existing_explicit_mapping(key: str) -> None:
    record = EVIDENCE["parts"][key]
    known = {c["bricklinkColorId"] for c in record["knownColors"]}
    expected = {c.color_id for c in LEGO_COLOR_CATALOGUE if c.bricklink_color_id in known}
    part = PART_BY_ID[key]
    assert part.verified_color_ids == expected == set(record["verifiedColorIds"])
    for color in LEGO_COLOR_CATALOGUE:
        assert part.supports_color_id(color.color_id) == (color.bricklink_color_id in known)
    assert not part.supports_color_id("ldraw:999")
    assert part.supports_color_id("ldraw:308") == (key in {"54200", "50950"})
    assert part.supports_color_id("ldraw:288") == (key != "3298")


@pytest.mark.parametrize("key", NEW_IDS)
def test_visual_qualification_cannot_grant_body_mechanics_or_fitting(key: str) -> None:
    part = PART_BY_ID[key]
    assert part.shape == "visual_only"
    assert part.slope_profile is None
    assert not part.fitter_enabled and part.fitter_order is None
    assert resolve_part_mechanical_metadata(part) is None
    for expanded in (False, True):
        assert key not in eligible_parts(expanded=expanded)
    with pytest.raises(ValueError, match="no qualified physical body"):
        local_physical_geometry(part)
    placement = core.BrickPlacement(part, core.GridPosition(0, 0, 0), 0)
    with pytest.raises(ValueError, match="Unevaluated or out-of-grid placement"):
        AssemblyIndex.build((placement,), np.ones((3, 2, 4), dtype=bool), expanded=True)
