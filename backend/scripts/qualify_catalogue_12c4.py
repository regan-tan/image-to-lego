"""Audited finishing-tile assemblies and source-underbody clearance measurements."""

import argparse
from pathlib import Path

import numpy as np

from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.v88_migration import raw_triangles
from scripts.qualify_catalogue_12c2 import part, qualify, save

IDS = ("3068b", "3069b", "14769")
ROOT = Path(__file__).resolve().parents[2]


def source_centres(key):
    """Inherited Shadow grid, expressed in LDraw X/Z LDU."""
    if key == "3069b":
        return ((-10, 0), (10, 0))
    return ((-10, -10), (-10, 10), (10, -10), (10, 10))


def fixture(key, angle):
    width = 1 if key == "3069b" else 2
    frame = PartLocalFrame(2, width, 1)
    local = [(x / 20 + 1, z / 20 + width / 2, 0) for x, z in source_centres(key)]
    cells = [rotate_part_local(p, frame, angle) for p in local]
    bases = tuple(part("3024", int(x) + 1, int(y) + 1, 0) for x, y, _ in cells)
    return (*bases, part(key, angle=angle))


def section_distances(triangles, height, centres):
    segments = []
    for triangle in triangles:
        points = []
        for a, b in zip(triangle, np.roll(triangle, -1, axis=0), strict=True):
            if min(a[1], b[1]) < height < max(a[1], b[1]):
                points.append((a + (b - a) * (height - a[1]) / (b[1] - a[1]))[[0, 2]])
        if len(points) == 2:
            segments.append(points)
    sections = np.asarray(segments)
    direction = sections[:, 1] - sections[:, 0]
    squared_length = np.sum(direction * direction, axis=1)
    sections = sections[squared_length > 0]
    direction = direction[squared_length > 0]
    distances = []
    for centre in centres:
        point = np.asarray(centre)
        fraction = np.clip(
            np.sum((point - sections[:, 0]) * direction, axis=1)
            / np.sum(direction * direction, axis=1),
            0,
            1,
        )
        nearest = sections[:, 0] + fraction[:, None] * direction
        distances.append(float(np.linalg.norm(nearest - point, axis=1).min()))
    return distances


def clearance_sections(key):
    source = ROOT / "part_geometry/ldraw_source"
    triangles = raw_triangles(source, key)
    conventional = raw_triangles(source, "3024")
    conventional_apothem = section_distances(conventional, -2, ((0, 0),))[0]
    records = []
    for height in (4.001, 5.0, 6.0, 6.999, 7.001, 7.999):
        centres = source_centres(key)
        distances = section_distances(triangles, height, centres)
        # The circular R6 primitive is faceted. Compare its authored apothem
        # to the conventional stud, rather than treating it as a smooth circle.
        for centre, distance in zip(centres, distances, strict=True):
            if distance < conventional_apothem:
                raise ValueError(
                    f"Source clearance smaller than authored conventional stud: {key}, {centre}"
                )
            records.append(
                {"sourceXZLdu": centre, "sourceYLdu": height, "nearestWallLdu": distance}
            )
        if key != "3069b":
            records.append(
                {
                    "sourceXZLdu": (0, 0),
                    "sourceYLdu": height,
                    "nearestWallLdu": section_distances(triangles, height, ((0, 0),))[0],
                    "admitted": False,
                }
            )
    return {"conventionalStudApothemLdu": conventional_apothem, "sections": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=False)
    save(output / "receiver-clearance.json", {key: clearance_sections(key) for key in IDS})
    qualify(output / "downstream", part_ids=IDS, make_fixture=fixture)
