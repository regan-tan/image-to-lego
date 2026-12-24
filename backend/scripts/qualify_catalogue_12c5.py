"""Source-backed upright structural fixtures and independent export readback."""

import argparse
from pathlib import Path

from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import (
    PartLocalFrame,
    ldraw_source_frame,
    ldraw_to_part_local,
    rotate_part_local,
)
from app.conversion.v88_migration import raw_triangles
from scripts.qualify_catalogue_12c2 import part, qualify, save
from scripts.qualify_catalogue_12c4 import section_distances

IDS = ("3063b", "3747b", "98138")
ROOT = Path(__file__).resolve().parents[2]


def source_centres(key, *, upper=False):
    """Independently transcribed exact root stud groups and Shadow base grids."""
    if key == "3063b":
        return ((20, 0), (0, -20))
    if key == "3747b":
        return tuple((x, z) for x in (-10, 10) for z in ((0, -20, -40) if upper else (0,)))
    if key == "60474":
        centres = tuple((x, z) for x in (-30, -10, 10, 30) for z in (-10, 10)) + tuple(
            (x, z) for x in (-10, 10) for z in (-30, 30)
        )
        return centres if upper else tuple(p for p in centres if max(map(abs, p)) == 30)
    if key == "98138":
        return () if upper else ((0, 0),)
    raise ValueError("Unreviewed structural fixture identity.")


def fixture(key, angle):
    record = PART_BY_ID[key]
    frame = PartLocalFrame(record.length_studs, record.width_studs, record.height_plates)

    def contacts(upper):
        for x, z in source_centres(key, upper=upper):
            point = ldraw_to_part_local(
                (x, 0 if upper else record.height_plates * 8, z), ldraw_source_frame(key)
            )
            rx, ry, _ = rotate_part_local(point, frame, angle)
            yield part("3024", int(rx) + 1, int(ry) + 1, 1 + record.height_plates if upper else 0)

    return (*contacts(False), part(key, angle=angle), *contacts(True))


def clearance_sections(key):
    source = ROOT / "part_geometry/ldraw_source"
    triangles = raw_triangles(source, key)
    bottom = 24 if key in ("3063b", "3747b") else 8
    apothem = section_distances(raw_triangles(source, "3024"), -2, ((0, 0),))[0]
    records = []
    for height in (bottom - 3.999, bottom - 3, bottom - 2, bottom - 1, bottom - 0.001):
        centres = source_centres(key)
        distances = section_distances(triangles, height, centres)
        for centre, distance in zip(centres, distances, strict=True):
            if distance < apothem:
                raise ValueError(f"Insufficient authored receiver clearance: {key}, {centre}")
            records.append(
                {"sourceXZLdu": centre, "sourceYLdu": height, "nearestWallLdu": distance}
            )
    return {"conventionalStudApothemLdu": apothem, "sections": records}


def blocked_round_plate_review():
    """Retain exact 60474 evidence without granting its failed lower contacts."""
    source = ROOT / "part_geometry/ldraw_source"
    triangles = raw_triangles(source, "60474")
    centres = source_centres("60474", upper=True)
    apothem = section_distances(raw_triangles(source, "3024"), -2, ((0, 0),))[0]
    sections = [
        {"sourceYLdu": height, "distancesLdu": section_distances(triangles, height, centres)}
        for height in (4.001, 5, 6, 7, 7.999)
    ]
    vertices = triangles.reshape(-1, 3)
    fringe = vertices[vertices[:, 1] > 8]
    return {
        "status": "visual-only; no nominal assembly admission",
        "sourceXZLdu": centres,
        "conventionalStudApothemLdu": apothem,
        "sections": sections,
        "centralSnapBelowBaseVerticesLdu": sorted(set(map(tuple, fringe))),
        "centralSnapOverrunLdu": float(fringe[:, 1].max() - 8),
        "restriction": "Outer eight receiver walls enter the conventional stud incircle. "
        "Central four flat-top supports intersect the authored snap fringe. "
        "No lower or upper, central, barrel, axle or specialised contacts admitted.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=False)
    save(output / "60474-blocked-review.json", blocked_round_plate_review())
    save(output / "receiver-clearance.json", {key: clearance_sections(key) for key in IDS})
    qualify(output / "downstream", part_ids=IDS, make_fixture=fixture)
