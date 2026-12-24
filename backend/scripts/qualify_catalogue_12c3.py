"""Generate the mirrored wing mechanical and source-clearance evidence."""

import argparse
from pathlib import Path

import numpy as np

from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.v88_migration import raw_triangles
from scripts.qualify_catalogue_12c2 import part, qualify, save

IDS = ("43722", "43723")
ROOT = Path(__file__).resolve().parents[2]


def source_centres(key):
    """Independent old-shadow locations, in LDraw source X/Z LDU."""
    hand = 1 if key == "43722" else -1
    return ((hand * 10, -20), (hand * 10, 0), (hand * 10, 20), (-hand * 10, 20))


def fixture(key, angle):
    # Convert the independent source centres, including the fourth receiver
    # which has no corresponding upper stud, to conventional plate anchors.
    frame = PartLocalFrame(3, 2, 1)
    local = [(z / 20 + 1.5, x / 20 + 1, 0) for x, z in source_centres(key)]
    cells = [rotate_part_local(point, frame, angle) for point in local]
    bases = tuple(part("3024", int(x) + 1, int(y) + 1, 0) for x, y, _ in cells)
    caps = tuple(part("3024", int(x) + 1, int(y) + 1, 2) for x, y, _ in cells[:3])
    return (*bases, part(key, angle=angle), *caps)


def clearance_sections(key):
    """Probe the actual source underside at four levels inside the 4 LDU socket."""
    triangles = raw_triangles(ROOT / "part_geometry/ldraw_source", key + "a")
    results = []
    for height in (4.001, 5.0, 6.0, 7.999):
        segments = []
        for triangle in triangles:
            points = []
            for a, b in zip(triangle, np.roll(triangle, -1, axis=0), strict=True):
                if min(a[1], b[1]) < height < max(a[1], b[1]):
                    point = a + (b - a) * (height - a[1]) / (b[1] - a[1])
                    points.append(point[[0, 2]])
            if len(points) == 2:
                segments.append(points)
        sections = np.asarray(segments)
        direction = sections[:, 1] - sections[:, 0]
        for centre in source_centres(key):
            point = np.asarray(centre)
            fraction = np.clip(
                np.sum((point - sections[:, 0]) * direction, axis=1)
                / np.sum(direction * direction, axis=1),
                0,
                1,
            )
            nearest = sections[:, 0] + fraction[:, None] * direction
            distance = float(np.linalg.norm(nearest - point, axis=1).min())
            if not np.isclose(distance, 6.0, rtol=0, atol=1e-9):
                raise ValueError(f"Source receiver clearance differs: {key}, {centre}, {height}")
            results.append(
                {"sourceXZLdu": centre, "sourceYLdu": height, "nearestWallLdu": distance}
            )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=False)
    save(output / "receiver-clearance.json", {key: clearance_sections(key) for key in IDS})
    qualify(output / "downstream", part_ids=IDS, make_fixture=fixture)
