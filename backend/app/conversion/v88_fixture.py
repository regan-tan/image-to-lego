"""Conservative mixed mechanics for the reviewed upright jumper fixture catalogue."""

from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from math import prod
from typing import NamedTuple

import numpy as np
from trimesh import Trimesh
from trimesh.intersections import mesh_plane

from app.conversion.v88_pose import (
    HALF_STUD_LDU,
    LDU_PER_PLATE,
    LDU_PER_STUD,
    UPRIGHT,
    PhysicalPlacement,
    Pose,
    Vector,
    rotate,
)

MECHANICAL_VERSION = "v88-upright-jumper-fixture-v1"
BUCKET = (LDU_PER_STUD, LDU_PER_STUD, LDU_PER_PLATE)
CELL_VOLUME_LDU_CUBED = prod(BUCKET)
STUD_RADIUS_LDU = 6
STUD_DEPTH_LDU = 4
UP = (0, 0, 1)
DOWN = (0, 0, -1)
MAX_PAIR_QUERIES = 20_000


class Connector(NamedTuple):
    position: Vector
    direction: Vector
    male: bool

    def transformed(self, pose: Pose) -> "Connector":
        return Connector(
            pose.point(self.position), rotate(pose.rotation, self.direction), self.male
        )

    def mates(self, other: "Connector") -> bool:
        x, y, z = other.direction
        return (
            abs(x) + abs(y) + abs(z) == 1
            and self.position == other.position
            and self.male != other.male
            and self.direction == (-x, -y, -z)
        )


class Box(NamedTuple):
    low: Vector
    high: Vector

    def overlaps(self, other: "Box") -> bool:
        return all(
            lo < other_hi and other_lo < hi
            for lo, hi, other_lo, other_hi in zip(self.low, self.high, *other, strict=True)
        )

    def buckets(self) -> Iterator[Vector]:
        (x0, y0, z0), (x1, y1, z1) = self
        sx, sy, sz = BUCKET
        for x in range(x0 // sx, (x1 - 1) // sx + 1):
            for y in range(y0 // sy, (y1 - 1) // sy + 1):
                for z in range(z0 // sz, (z1 - 1) // sz + 1):
                    yield x, y, z

    def transformed(self, pose: Pose) -> "Box":
        # Opposite corners stay opposite under signed permutations.
        a, b = pose.point(self.low), pose.point(self.high)
        return Box(
            (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2])),
            (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2])),
        )


@dataclass(frozen=True, slots=True)
class ReviewedPart:
    ldraw_id: str
    length: int
    studs: tuple[int, ...]
    receivers: tuple[int, ...]
    required_supports: int


# Plate 3023b and 3024 use the existing trusted rectangular family contract.
# 15573 is restricted to both end receivers on standard studs and a 3024 cap.
REGISTRY = {
    "3023": ReviewedPart("3023b", 40, (10, 30), (10, 30), 1),
    "3024": ReviewedPart("3024", 20, (10,), (10,), 1),
    "15573": ReviewedPart("15573", 40, (20,), (10, 30), 2),
}
# The fixture admits only black. LEGO element 6092587 establishes the jumper
# colour. Rectangular stock uses the V8.3 element-verified black plate colours.
FIXTURE_COLOR_ID = "ldraw:0"
COMPATIBLE_PAIRS = frozenset(
    {("3023", "3023"), ("3023", "3024"), ("3024", "3024"), ("3023", "15573"), ("15573", "3024")}
)


def placement(part_id: str, pose: Pose) -> PhysicalPlacement:
    part = REGISTRY[part_id]
    return PhysicalPlacement(
        part_id, part.ldraw_id, FIXTURE_COLOR_ID, pose, (part.length // 2, 10, LDU_PER_PLATE)
    )


def connectors(part_id: str, pose: Pose) -> tuple[Connector, ...]:
    part = REGISTRY[part_id]
    local = (
        *(Connector((x, 10, LDU_PER_PLATE), UP, True) for x in part.studs),
        *(Connector((x, 10, 0), DOWN, False) for x in part.receivers),
    )
    return tuple(connector.transformed(pose) for connector in local)


def aligned_cap(jumper: PhysicalPlacement) -> PhysicalPlacement:
    """Solve the cap pose by subtracting its receiver from the jumper's male stud."""
    if jumper.part_id != "15573":
        raise ValueError("Offset cap requires the reviewed jumper.")
    top = connectors(jumper.part_id, jumper.pose)[0].position
    receiver = connectors("3024", Pose((0, 0, 0)))[1].position
    return placement("3024", Pose((top[0] - receiver[0], top[1] - receiver[1], top[2])))


def _stud_box(c: Connector) -> Box:
    x, y, z = c.position
    r = STUD_RADIUS_LDU
    return Box((x - r, y - r, z), (x + r, y + r, z + STUD_DEPTH_LDU))


def receiver_source_sections(part_id: str, triangles: np.ndarray) -> dict[str, object]:
    """Check nominal receiver clearance against authentic LDraw wall sections."""
    part = REGISTRY[part_id]
    vertices = triangles.reshape(-1, 3)
    mesh = Trimesh(vertices=vertices, faces=np.arange(len(vertices)).reshape(-1, 3), process=False)
    section_depths = (4.125, 5.25, 6.25, 7.75)
    minimums: list[list[float]] = []
    for x in part.receivers:
        center = np.asarray((x - part.length // 2, 0))
        distances = []
        for depth in section_depths:
            segments = mesh_plane(  # type: ignore[no-untyped-call]
                mesh, plane_normal=(0, 1, 0), plane_origin=(0, depth, 0)
            )[..., (0, 2)]
            left, right = segments[:, 0], segments[:, 1]
            crosses = (left[:, 1] > center[1]) != (right[:, 1] > center[1])
            starts, ends = left[crosses], right[crosses]
            crossing_x = starts[:, 0] + (center[1] - starts[:, 1]) * (
                (ends[:, 0] - starts[:, 0]) / (ends[:, 1] - starts[:, 1])
            )
            if np.count_nonzero(crossing_x > center[0]) % 2:
                raise ValueError(f"LDraw receiver section is obstructed for {part_id}.")
            vector = right - left
            norm = (vector**2).sum(axis=1)
            active = norm > 0
            vector, left, norm = vector[active], left[active], norm[active]
            along = np.clip(((center - left) * vector).sum(axis=1) / norm, 0, 1)
            distances.append(
                float(np.linalg.norm(left + along[:, None] * vector - center, axis=1).min())
            )
        minimums.append(distances)
    if min(min(values) for values in minimums) < STUD_RADIUS_LDU - 1e-6:
        raise ValueError(
            f"LDraw receiver clearance is below the nominal stud radius for {part_id}."
        )
    return {"planeDepthsLdu": section_depths, "radiusByReceiverAndDepthLdu": minimums}


def validate_fixture(
    parts: tuple[PhysicalPlacement, ...],
    allowed: np.ndarray,
    foundation: tuple[PhysicalPlacement, ...],
    *,
    cap: int,
    max_pair_queries: int = MAX_PAIR_QUERIES,
) -> dict[str, int]:
    """Independently rebuild buckets, connector engagements and ascending supports."""
    if not foundation or parts[: len(foundation)] != foundation or len(parts) > cap:
        raise ValueError("Foundation changed or part cap exceeded.")
    if len(foundation) != 1 or foundation[0].part_id not in {"3023", "3024"}:
        raise ValueError("Fixture requires one standard foundation plate.")
    bodies: list[Box] = []
    interfaces: list[tuple[Connector, ...]] = []
    buckets: dict[Vector, list[int]] = defaultdict(list)
    studs_by_point: dict[Vector, list[tuple[int, Connector]]] = defaultdict(list)
    supports: list[set[int]] = [set() for _ in parts]
    engaged: set[tuple[int, int, Vector]] = set()
    material: Counter[Vector] = Counter()
    occupied_centres: set[Vector] = set()
    volume = 0
    for i, part in enumerate(parts):
        definition = REGISTRY.get(part.part_id)
        if (
            definition is None
            or part.pose.rotation not in UPRIGHT.values()
            or part != placement(part.part_id, part.pose)
            or part.pose.translation[2] % LDU_PER_PLATE
            or any(axis % HALF_STUD_LDU for axis in part.pose.translation[:2])
        ):
            raise ValueError("Unevaluated part configuration.")
        body = Box((0, 0, 0), (definition.length, 20, LDU_PER_PLATE)).transformed(part.pose)
        bodies.append(body)
        volume += definition.length * LDU_PER_STUD * LDU_PER_PLATE
        if (i < len(foundation)) != (body.low[2] == 0):
            raise ValueError("Only unchanged foundation placements may start at ground.")
        if i == 0 and any(axis % LDU_PER_STUD for axis in body.low[:2]):
            raise ValueError("Foundation must use whole-stud placement.")
        for cell in body.buckets():
            if not all(0 <= v < n for v, n in zip(cell, allowed.shape, strict=True)):
                raise ValueError("Body out of bounds.")
            if not allowed[cell]:
                raise ValueError("Body occupies strictly protected space.")
            buckets[cell].append(i)
            cell_origin = tuple(axis * size for axis, size in zip(cell, BUCKET, strict=True))
            cell_volume = 1
            at_centre = True
            for lo, hi, start, size in zip(body.low, body.high, cell_origin, BUCKET, strict=True):
                cell_volume *= min(hi, start + size) - max(lo, start)
                at_centre &= lo <= start + size // 2 < hi
            material[cell] += cell_volume
            if at_centre:
                occupied_centres.add(cell)
        current = connectors(part.part_id, part.pose)
        interfaces.append(current)
        for connector in current:
            if connector.male:
                studs_by_point[connector.position].append((i, connector))

    for upper, current in enumerate(interfaces):
        for receiver in current:
            if receiver.male:
                continue
            for lower, stud in studs_by_point.get(receiver.position, ()):
                pair = (parts[lower].part_id, parts[upper].part_id)
                if pair in COMPATIBLE_PAIRS and stud.mates(receiver):
                    supports[upper].add(lower)
                    engaged.add((lower, upper, receiver.position))

    # A fixture has one prevalidated ground seed. Every later support must
    # descend strictly in height and originate in that seed's structure.
    grounded = {0}
    for upper in sorted(range(1, len(parts)), key=lambda i: (bodies[i].low[2], i)):
        required = REGISTRY[parts[upper].part_id].required_supports
        contact_count = sum(
            (lower, upper, receiver.position) in engaged
            for lower in supports[upper] & grounded
            for receiver in interfaces[upper]
            if not receiver.male
        )
        if contact_count < required:
            raise ValueError("Unsupported placement or insufficient verified engagement.")
        if any(axis % LDU_PER_STUD for axis in bodies[upper].low[:2]) and (
            parts[upper].part_id != "3024"
            or not any(parts[lower].part_id == "15573" for lower in supports[upper])
        ):
            raise ValueError("Offset placement requires direct jumper anchoring.")
        grounded.add(upper)

    queries = 0
    for i, body in enumerate(bodies):
        nearby = {j for cell in body.buckets() for j in buckets[cell] if j > i}
        for j in sorted(nearby):
            queries += 1
            if queries > max_pair_queries:
                raise ValueError("Physical query budget exhausted.")
            if body.overlaps(bodies[j]):
                raise ValueError("Positive-volume body collision.")
        for stud in interfaces[i]:
            if not stud.male:
                continue
            sweep = _stud_box(stud)
            nearby = {j for cell in sweep.buckets() for j in buckets.get(cell, ()) if j != i}
            for j in sorted(nearby):
                queries += 1
                if queries > max_pair_queries:
                    raise ValueError("Physical query budget exhausted.")
                if sweep.overlaps(bodies[j]) and (i, j, stud.position) not in engaged:
                    raise ValueError("Unverified stud/body clearance.")
    return {
        "parts": len(parts),
        "foundationParts": len(foundation),
        "connectorEngagements": len(engaged),
        "connectorEdges": sum(map(len, supports)),
        "spatialBuckets": len(buckets),
        "bodyAndStudQueries": queries,
        "positiveVolumeBodyCells": len(material),
        "fullBodyCells": sum(
            cell_volume == CELL_VOLUME_LDU_CUBED for cell_volume in material.values()
        ),
        "cellCentreBodyCells": len(occupied_centres),
        "nominalBodyVolumeLduCubed": volume,
    }
