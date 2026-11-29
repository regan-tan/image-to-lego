"""Offline geometry screens. A passing body test never admits a physical pose."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import product

import numpy as np

from app.conversion.v84_parts import _profile
from app.conversion.v88_fixture import BUCKET, Box
from app.conversion.v88_pose import (
    HALF_STUD_LDU,
    LDU_PER_PLATE,
    LDU_PER_STUD,
    UPRIGHT,
    Matrix,
    PhysicalPlacement,
    Pose,
    Vector,
    compose,
)
from app.conversion.v810_reconstruction import SIDEWAYS
from app.conversion.wedge_41769_41770 import transformed_footprint

GRID = np.asarray(BUCKET)
SIDE_ROTATIONS = tuple(compose(turn, SIDEWAYS) for turn in UPRIGHT.values())
HALF_PLATE_LDU = LDU_PER_PLATE // 2
INTERSECTION_TOLERANCE_LDU = 1e-8


@dataclass(frozen=True, slots=True)
class Prism:
    """A convex polygon extruded along one of the local coordinate axes."""

    axes: Vector
    polygon: np.ndarray
    depth: int

    def overlaps(self, pose: Pose, low: np.ndarray, high: np.ndarray) -> bool:
        """Positive-volume overlap with a world box."""
        matrix = np.asarray(pose.rotation)
        first = (low - pose.translation) @ matrix
        second = (high - pose.translation) @ matrix
        lo = np.minimum(first, second)
        hi = np.maximum(first, second)
        a, b, c = self.axes
        if hi[c] <= 0 or lo[c] >= self.depth:
            return False
        edges = np.roll(self.polygon, -1, axis=0) - self.polygon
        normals = np.concatenate((np.eye(2), edges[:, ::-1] * (-1, 1)))
        corners = np.asarray(list(product((lo[a], hi[a]), (lo[b], hi[b]))))
        window = corners @ normals.T
        shape = self.polygon @ normals.T
        return bool(
            np.all(window.max(axis=0) > shape.min(axis=0) + INTERSECTION_TOLERANCE_LDU)
            and np.all(shape.max(axis=0) > window.min(axis=0) + INTERSECTION_TOLERANCE_LDU)
        )


def shaped_body(part_id: str) -> tuple[Box, tuple[Prism, ...]]:
    if part_id in {"41769", "41770"}:
        footprint = np.asarray(transformed_footprint(part_id, 0, 0, 0)) * LDU_PER_STUD
        return (
            Box((0, 0, 0), (4 * LDU_PER_STUD, 2 * LDU_PER_STUD, LDU_PER_PLATE)),
            (Prism((0, 1, 2), footprint, LDU_PER_PLATE),),
        )
    if part_id != "11477":
        raise ValueError("No reviewed nominal silhouette for this screen.")
    breaks, roof, floor = _profile(part_id)
    prisms = []
    for i, bottom in enumerate(floor):
        left, right = breaks[i : i + 2] * LDU_PER_STUD
        lower = bottom * LDU_PER_PLATE
        left_top, right_top = roof[i : i + 2] * LDU_PER_PLATE
        polygon = np.asarray(((left, lower), (right, lower), (right, right_top), (left, left_top)))
        prisms.append(Prism((0, 2, 1), polygon, LDU_PER_STUD))
    return (
        Box((0, 0, 0), (2 * LDU_PER_STUD, LDU_PER_STUD, 2 * LDU_PER_PLATE)),
        tuple(prisms),
    )


def shaped_centres(prisms: tuple[Prism, ...], pose: Pose, centre: np.ndarray) -> bool:
    # Treat a point on an internal facet break as covered by the union. Clip
    # its vertical position against the profile, including the underside step.
    local = (centre - pose.translation) @ np.asarray(pose.rotation)
    for prism in prisms:
        a, b, c = prism.axes
        if not 0 <= local[c] < prism.depth:
            continue
        polygon = prism.polygon
        point = local[[a, b]]
        edges = np.roll(polygon, -1, axis=0) - polygon
        delta = point - polygon
        cross = edges[:, 0] * delta[:, 1] - edges[:, 1] * delta[:, 0]
        if np.all(cross >= -INTERSECTION_TOLERANCE_LDU):
            return True
    return False


def material_cells(body: Box, pose: Pose, prisms: tuple[Prism, ...] = ()) -> Iterator[Vector]:
    for cell in body.transformed(pose).buckets():
        low = np.asarray(cell) * GRID
        if not prisms or any(prism.overlaps(pose, low, low + GRID) for prism in prisms):
            yield cell


def box_counts(mask: np.ndarray) -> np.ndarray:
    """Integral of a boolean cell mask, with zero padding for exact box queries."""
    return np.pad(mask.astype(np.int32), ((1, 0),) * 3).cumsum(0).cumsum(1).cumsum(2)


def rectangular_translations(
    local: Box, rotation: Matrix, centre: Vector, *, step: Vector = (1, 1, 1)
) -> np.ndarray:
    """All translations on the declared lattice covering the centre (half-open box)."""
    box = local.transformed(Pose((0, 0, 0), rotation))
    ranges = [
        range(-((hi - point - 1) // stride) * stride, point - lo + 1, stride)
        for lo, hi, point, stride in zip(*box, centre, step, strict=True)
    ]
    return np.asarray(list(product(*ranges)), dtype=int).reshape(-1, 3)


def rectangular_permission(
    local: Box, rotation: Matrix, translations: np.ndarray, prohibited: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return the in-grid candidate mask and a separate strict permission mask."""
    box = local.transformed(Pose((0, 0, 0), rotation))
    low = (translations + box.low) // GRID
    high = (translations + box.high + GRID - 1) // GRID
    inside = ((low >= 0) & (high < prohibited.shape)).all(axis=1)
    x0, y0, z0 = low[inside].T
    x1, y1, z1 = high[inside].T
    count = (
        prohibited[x1, y1, z1]
        - prohibited[x0, y1, z1]
        - prohibited[x1, y0, z1]
        - prohibited[x1, y1, z0]
        + prohibited[x0, y0, z1]
        + prohibited[x1, y0, z0]
        + prohibited[x0, y1, z0]
        - prohibited[x0, y0, z0]
    )
    legal = inside.copy()
    legal[inside] = count == 0
    return inside, legal


def shaped_translations(local: Box, rotation: Matrix, centre: Vector) -> np.ndarray:
    # Bounded diagnostic lattice, unlike the exhaustive integer box screen.
    return rectangular_translations(
        local, rotation, centre, step=(HALF_STUD_LDU, HALF_STUD_LDU, HALF_PLATE_LDU)
    )


@dataclass(frozen=True, slots=True)
class Adapter:
    source_origin: Vector
    bodies: tuple[Box, ...]
    lateral_studs: tuple[Vector, ...]
    upright_receivers: tuple[Vector, ...]


# Local nominal silhouettes measured from the installed LDraw DATs. Receiver
# points below are hypotheses for a geometry probe. They confer no admission.
ADAPTERS = {
    "87087": Adapter((10, 10, 24), (Box((0, 0, 0), (20, 20, 24)),), ((10, 0, 14),), ((10, 10, 0),)),
    "4070": Adapter(
        (10, 10, 24),
        (Box((0, 0, 0), (20, 20, 4)), Box((0, 4, 4), (20, 20, 24))),
        ((10, 4, 14),),
        ((10, 10, 0),),
    ),
    "99207": Adapter(
        (20, 10, 8),
        (Box((0, 0, 0), (40, 20, 8)), Box((0, -4, 0), (40, 0, 40))),
        ((10, -4, 10), (30, -4, 10), (10, -4, 30), (30, -4, 30)),
        ((10, 10, 0), (30, 10, 0)),
    ),
}
CAP_BODIES = {
    part_id: Box((0, 0, 0), (LDU_PER_STUD, LDU_PER_STUD, height))
    for part_id, height in (("3024", LDU_PER_PLATE), ("3005", 3 * LDU_PER_PLATE))
}


def lateral_pairs(
    part_id: str, cap_id: str, centre: Vector
) -> Iterator[tuple[PhysicalPlacement, PhysicalPlacement, tuple[Box, ...]]]:
    """Probe a whole-grid upright adapter with one exactly aligned lateral cap."""
    geometry = ADAPTERS[part_id]
    cap_body = CAP_BODIES[cap_id]
    for upright in UPRIGHT.values():
        side = compose(upright, SIDEWAYS)
        for stud in geometry.lateral_studs:
            # In adapter local axes the cap receiver faces +Y.
            x, y, z = stud
            relative: Vector = (x - HALF_STUD_LDU, y, z - HALF_STUD_LDU)
            local_cap = cap_body.transformed(Pose(relative, SIDEWAYS))
            for tx, ty, tz in rectangular_translations(local_cap, upright, centre, step=BUCKET):
                anchor_pose = Pose((int(tx), int(ty), int(tz)), upright)
                anchor = PhysicalPlacement(
                    part_id, part_id, "16", anchor_pose, geometry.source_origin
                )
                cap_pose = Pose(anchor_pose.point(relative), side)
                cap = PhysicalPlacement(
                    cap_id, cap_id, "16", cap_pose, (HALF_STUD_LDU, HALF_STUD_LDU, cap_body.high[2])
                )
                bodies = tuple(box.transformed(anchor_pose) for box in geometry.bodies)
                yield anchor, cap, (*bodies, cap_body.transformed(cap_pose))
