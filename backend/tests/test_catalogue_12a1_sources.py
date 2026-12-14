"""Source and admission checks for the restricted M12A.1 visual imports."""

import json
from pathlib import Path

import numpy as np
import pytest

from app.conversion.experimental_assembly import REVIEWED_IDS
from app.conversion.part_catalogue import FITTER_PARTS, PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, ldraw_to_part_local
from app.conversion.part_geometry import load_part_geometry
from scripts.export_canonical_ldraw import source_vertices

ROOT = Path(__file__).resolve().parents[2]
PARTS = (
    ("3009", 6, 1, 3),
    ("3008", 8, 1, 3),
    ("2456", 6, 2, 3),
    ("3007", 8, 2, 3),
    ("3666", 6, 1, 1),
    ("3460", 8, 1, 1),
    ("3795", 6, 2, 1),
    ("3034", 8, 2, 1),
)


@pytest.mark.parametrize(("part_id", "length", "width", "height"), PARTS)
def test_restricted_import_matches_source_frame(
    part_id: str, length: int, width: int, height: int
) -> None:
    part = PART_BY_ID[part_id]
    assert (part.length_studs, part.width_studs, part.height_plates) == (length, width, height)
    assert part.shape == "rectangular"
    assert not part.fitter_enabled
    assert part.verified_color_ids == frozenset({"ldraw:0"})
    assert part_id in REVIEWED_IDS
    assert part_id not in {p.part_id for p in FITTER_PARTS}
    asset = load_part_geometry(part_id)
    assert asset is not None
    source = source_vertices(part_id)
    points = np.asarray(
        [ldraw_to_part_local(tuple(point), ldraw_source_frame(part_id)) for point in source]
    )
    # The mesh importer rebases to its true minima and rounds to six decimals.
    assert points.min(axis=0) == pytest.approx((0, 0, 0), abs=1e-6)
    np.testing.assert_allclose(
        np.asarray(asset.positions).reshape(-1, 3), points, atol=5.01e-7, rtol=0
    )
    assert points.max(axis=0) == pytest.approx((length, width, height + 0.5), abs=1e-6)
    raw = json.loads(
        (ROOT / "backend/app/conversion/part_geometry_assets" / f"{part_id}.json").read_text()
    )
    assert raw["source"]["file"] == f"parts/{part_id}.dat"
