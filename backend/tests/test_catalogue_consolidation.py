"""Milestone 2 parity against metadata captured before identity consolidation."""

import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

from app.conversion import core
from app.conversion.mechanical_connectors import resolve_part_mechanical_metadata
from app.conversion.part_catalogue import ALL_PARTS, FITTER_PARTS, PART_BY_ID
from app.conversion.part_coordinates import LDRAW_SOURCE_FRAME_BY_PART_ID
from app.conversion.part_geometry import ASSET_DIRECTORY
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts
from app.conversion.v83_palette import ELEMENT_BY_PAIR, PALETTE, verified
from app.conversion.v83_surface import apply_colour
from app.conversion.v84_parts import (
    EXTRA_PART_IDS,
    EXTRA_PARTS,
    _world_interfaces,
    extra_body_triangles,
    extra_cells,
)
from app.conversion.v88_fixture import COMPATIBLE_PAIRS, REGISTRY
from app.conversion.v817_lateral import SUPPORTED_ADAPTERS
from app.conversion.v817_screening import ADAPTERS

ROOT = Path(__file__).resolve().parents[2]
BEFORE = json.loads(
    (Path(__file__).parent / "fixtures/catalogue_milestone_2_before.json").read_text()
)


# The two wedges alone were deliberately corrected from a mirrored source mapping.
CORRECTED_WEDGE_ASSETS = {
    "41769.json": "67b5b6d1f003e2f6e2dab11dcd04b047dba9b719a3973b123da3817c99666fbe",
    "41770.json": "2d31975fd241e4859511a363936908fdfa0865bc0ec60447b90c7376b4e386f2",
}


def test_existing_records_and_colour_subsets_are_unchanged() -> None:
    current = {part.part_id: asdict(part) for part in ALL_PARTS}
    # JSON normalization only converts immutable sets/tuples to snapshot arrays.
    current = json.loads(json.dumps(current, default=sorted))
    for previous in BEFORE["allParts"]:
        assert current.pop(previous["part_id"]) == previous
    assert current == {key: BEFORE["extraParts"][key] for key in ("11477", "3040b")}
    assert [part.part_id for part in FITTER_PARTS] == BEFORE["fitterIds"]


def test_experimental_admission_and_colour_evidence_remain_scoped() -> None:
    for expanded in (False, True):
        assert list(eligible_parts(expanded=expanded)) == BEFORE["eligible"][str(expanded)]
    assert EXTRA_PART_IDS == ("11477", "15068", "3040b")
    assert list(EXTRA_PARTS) == list(EXTRA_PART_IDS)
    for key in EXTRA_PART_IDS:
        assert EXTRA_PARTS[key] is PART_BY_ID[key]
        assert not PART_BY_ID[key].fitter_enabled
        assert PART_BY_ID[key].fitter_order is None
        assert resolve_part_mechanical_metadata(PART_BY_ID[key]) is None
    assert sorted([p, c, e] for (p, c), e in ELEMENT_BY_PAIR.items()) == BEFORE["supplementalPairs"]
    for key in ("11477", "3040b"):
        part = PART_BY_ID[key]
        expected = set(BEFORE["extraParts"][key]["verified_color_ids"])
        expected.update(c for p, c in ELEMENT_BY_PAIR if p == key)
        assert {color.color_id for color in PALETTE if verified(part, color)} == expected
        assert not part.supports_color_id("ldraw:4")
        assert not part.supports_color_id("ldraw:999")


def test_source_variants_and_coordinate_frames_are_unchanged() -> None:
    frames = json.loads(
        json.dumps({key: asdict(frame) for key, frame in LDRAW_SOURCE_FRAME_BY_PART_ID.items()})
    )
    width_signs = {key: frame.pop("width_sign") for key, frame in frames.items()}
    assert frames == BEFORE["frames"]
    assert {key for key, sign in width_signs.items() if sign != 1} == {"41769", "41770"}
    assert PART_BY_ID["11477"].ldraw_id == "11477"
    assert PART_BY_ID["3040b"].ldraw_id == "3040b"
    assert PART_BY_ID["3040b"].bricklink_id == "3040"
    for key in ("11477", "3040b"):
        assert PART_BY_ID[key].geometry_asset == key


def test_all_existing_geometry_assets_and_source_primitives_are_unchanged() -> None:
    assert {
        path.name: sha256(path.read_bytes()).hexdigest() for path in ASSET_DIRECTORY.glob("*.json")
    } == BEFORE["assets"] | CORRECTED_WEDGE_ASSETS
    sources = {
        path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in (ROOT / "part_geometry/ldraw_source").rglob("*.dat")
    }
    assert (
        sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()
        == BEFORE["sourceTreeSha256"]
    )


@pytest.mark.parametrize("key", EXTRA_PART_IDS)
def test_v84_body_occupancy_collision_and_connectors_match_before(key: str) -> None:
    previous = BEFORE["extraGeometry"][key]
    # Ignore platform trig rounding below 1e-12 stud/plate units.
    triangles = json.dumps(np.round(extra_body_triangles(key), 12).tolist()).encode()
    assert sha256(triangles).hexdigest() == previous["trianglesSha256"]
    for angle in (0, 90, 180, 270):
        pose = previous["poses"][str(angle)]
        placement = core.BrickPlacement(EXTRA_PARTS[key], core.GridPosition(2, 3, 4), angle)
        studs, receivers = _world_interfaces(placement)
        assert json.loads(json.dumps([asdict(c) for c in studs])) == pose["studs"]
        assert json.loads(json.dumps([asdict(c) for c in receivers])) == pose["receivers"]
        assert extra_cells(key, angle, positive_volume=False).tolist() == pose["centerCells"]
        assert extra_cells(key, angle, positive_volume=True).tolist() == pose["volumeCells"]


def test_offset_and_lateral_identities_remain_in_existing_experiments() -> None:
    assert {"15573", "4070", "87087", "99207"}.isdisjoint(PART_BY_ID)
    assert (
        json.loads(json.dumps({k: asdict(v) for k, v in REGISTRY.items()}))
        == BEFORE["offsetRegistry"]
    )
    assert json.loads(json.dumps(sorted(COMPATIBLE_PAIRS))) == BEFORE["offsetPairs"]
    assert (
        json.loads(json.dumps({k: asdict(v) for k, v in ADAPTERS.items()}))
        == BEFORE["lateralAdapters"]
    )
    assert frozenset(("4070", "87087")) == SUPPORTED_ADAPTERS


@pytest.mark.parametrize("key", ("11477", "3040b"))
def test_central_identity_does_not_admit_an_unreviewed_colour(key: str) -> None:
    red = next(color for color in PALETTE if color.color_id == "ldraw:4")
    placement = apply_colour(
        core.BrickPlacement(PART_BY_ID[key], core.GridPosition(0, 0, 0), 0), red
    )
    with pytest.raises(ValueError, match="Unevaluated or out-of-grid placement"):
        AssemblyIndex.build((placement,), np.ones((2, 2, 4), dtype=bool), expanded=True)
