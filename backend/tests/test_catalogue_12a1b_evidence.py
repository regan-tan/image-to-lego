"""Source-backed stud and underside evidence; no mechanical admission."""

from collections import Counter
from pathlib import Path

import pytest

from app.conversion.connector_evidence import (
    CanonicalDirection,
    ConnectorFeatureKind,
    extract_connector_evidence,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, ldraw_source_frame, rotate_part_local

ROOT = Path(__file__).resolve().parents[2] / "part_geometry" / "ldraw_source"
PARTS = (
    ("3009", 6, 1),
    ("3008", 8, 1),
    ("2456", 6, 2),
    ("3007", 8, 2),
    ("3666", 6, 1),
    ("3460", 8, 1),
    ("3795", 6, 2),
    ("3034", 8, 2),
)


@pytest.mark.parametrize(("part_id", "length", "width"), PARTS)
def test_source_interfaces(part_id: str, length: int, width: int) -> None:
    part = PART_BY_ID[part_id]
    evidence = extract_connector_evidence(
        ROOT,
        part_id=part_id,
        source_file=f"{part_id}.dat",
        source_frame=ldraw_source_frame(part_id),
        part_family=part.family,
    )
    studs = [e for e in evidence if e.feature_kind == ConnectorFeatureKind.MALE_STUD]
    underside = [e for e in evidence if e.feature_kind != ConnectorFeatureKind.MALE_STUD]
    expected = {
        (x + 0.5, y + 0.5, float(part.height_plates)) for x in range(length) for y in range(width)
    }
    assert {e.canonical_coordinate for e in studs} == expected
    assert len(studs) == length * width
    assert all(e.direction == CanonicalDirection.POSITIVE_Z for e in studs)
    kind = (
        ConnectorFeatureKind.UNDERSIDE_SMALL_STUD_TUBE
        if width == 1
        else ConnectorFeatureKind.UNDERSIDE_RING_TUBE
    )
    assert Counter(e.feature_kind for e in underside) == {kind: length - 1}
    assert all(e.direction == CanonicalDirection.NEGATIVE_Z for e in underside)
    # Tubes lie between stud centres; they are evidence of underside geometry,
    # not individually verified receiver connectors.
    assert all(not e.on_standard_rectangular_stud_grid for e in underside)
    frame = PartLocalFrame(length, width, part.height_plates)
    for angle in (0, 90, 180, 270):
        rotated = {rotate_part_local(p, frame, angle) for p in expected}
        dx, dy = (width, length) if angle in (90, 270) else (length, width)
        assert rotated == {
            (x + 0.5, y + 0.5, float(part.height_plates)) for x in range(dx) for y in range(dy)
        }
