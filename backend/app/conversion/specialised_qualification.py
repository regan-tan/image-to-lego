"""Milestone 4A offline bodies and nominal contacts; never fitting admission.

Bodies fill unverified hollow mould cavities. Studs are separate interfaces.
The cheese body also fills transverse corner rounding. Each longitudinal facet
is a closed convex prism; their union preserves the 50950 underside step.
See part_geometry/milestone-4a-qualification.json for source and evidence scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from math import isfinite

import numpy as np
from numpy.typing import NDArray

from app.conversion.connector_evidence import CanonicalDirection
from app.conversion.core import PLATE_HEIGHT_MM, STUD_WIDTH_MM, BrickPlacement
from app.conversion.mechanical_connectors import (
    MechanicalConnector,
    MechanicalInterfaceKind,
    MechanicalProvenance,
    WorldMechanicalConnector,
    matching_vertical_connectors,
    resolve_part_mechanical_metadata,
    transform_connector_to_world,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, Point3, rotate_part_local
from app.conversion.physical_geometry import (
    SUBDIVISIONS_PER_PLATE,
    SUBDIVISIONS_PER_STUD,
    MicroCell,
)

QUALIFICATION_PART_IDS = ("54200", "3039", "3298", "50950")
QUARTER_TURNS = (0, 90, 180, 270)
MM_SCALE = (STUD_WIDTH_MM, STUD_WIDTH_MM, PLATE_HEIGHT_MM)
# Reject uncertain sub-nanometre separation conservatively; never erase a small overlap.
SEPARATION_ROUNDOFF_MM = 1e-10
# Covers differing source/visual decimal stages (0.0000064 mm), capped at the roof.
CURVE_ROOF_PAD_PLATES = 2e-6
# Standard stud.dat / LDCad studC: radius 6 LDU, height 4 LDU.
STUD_RADIUS_MM = 2.4
STUD_HEIGHT_MM = 1.6
FloatArray = NDArray[np.float64]

# Vertex order for each convex longitudinal prism: near XZ loop, then far loop.
_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (0, 4))


@dataclass(frozen=True, slots=True)
class QualifiedBody:
    part_id: str
    frame: PartLocalFrame
    # x0, x1, roof0, roof1, bottom, in local stud/plate units.
    facets: tuple[tuple[float, float, float, float, float], ...]

    @property
    def volume_mm3(self) -> float:
        return (
            sum(
                (end - start) * ((low + high) / 2 - bottom)
                for start, end, low, high, bottom in self.facets
            )
            * self.frame.width_studs
            * STUD_WIDTH_MM**2
            * PLATE_HEIGHT_MM
        )

    def contains(self, point: Point3) -> bool:
        x, y, z = point
        if not all(isfinite(value) for value in point):
            raise ValueError("Body query must be finite.")
        return 0 <= y <= self.frame.width_studs and any(
            start <= x <= end and bottom <= z <= low + (high - low) * (x - start) / (end - start)
            for start, end, low, high, bottom in self.facets
        )

    def prisms(self) -> tuple[FloatArray, ...]:
        return tuple(
            np.asarray(
                [(start, 0, bottom), (end, 0, bottom), (end, 0, high), (start, 0, low)]
                + [
                    (start, self.frame.width_studs, bottom),
                    (end, self.frame.width_studs, bottom),
                    (end, self.frame.width_studs, high),
                    (start, self.frame.width_studs, low),
                ],
                dtype=float,
            )
            for start, end, low, high, bottom in self.facets
        )


@cache
def qualified_body(part_id: str) -> QualifiedBody:
    """Explicit opt-in for four exact source variants, not a catalogue fallback."""
    if part_id not in QUALIFICATION_PART_IDS:
        raise ValueError(f"No Milestone 4A body for {part_id!r}.")
    part = PART_BY_ID[part_id]
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    profile: tuple[tuple[float, float], ...]
    if part_id == "54200":
        # Projection of the actual rounded/flattened source roof across its width.
        # The intermediate rounded-corner vertex (.9175, 1.87625) lies just
        # below this upper projection; retaining it would undercut a source face.
        profile = ((0.0, 0.5), (0.8, 1.7), (0.966665, 1.95), (1.0, 1.95))
    elif part_id == "3039":
        profile = ((0.0, 0.5), (1.0, 3.0), (2.0, 3.0))
    elif part_id == "3298":
        profile = ((0.0, 0.5), (2.0, 3.0), (3.0, 3.0))
    else:
        # Exact decimal vertices of 48/1-8cyli.dat under 50950's 2026-06 transform.
        # Do not replace these facets with an ideal trigonometric cylinder.
        primitive = (
            (0.7071, 0.7071),
            (0.7934, 0.6088),
            (0.8660, 0.5),
            (0.9239, 0.3827),
            (0.9659, 0.2588),
            (0.9914, 0.1305),
            (1.0, 0.0),
        )
        points = [
            (3 - 84.8536 * sine / 20, 3 - 68.2828 * (1 - cosine) / 8) for cosine, sine in primitive
        ]
        # Fill the tiny decimal-source gap between the primitive and explicit toe.
        points[0] = (0.0, max(0.5, points[0][1]))
        points = [(round(x, 6), min(3.0, z + CURVE_ROOF_PAD_PLATES)) for x, z in points]
        for (start, low), (end, high) in zip(points[:-1], points[1:], strict=True):
            if start < 2 < end:
                points.append((2.0, low + (high - low) * (2 - start) / (end - start)))
                break
        profile = tuple(sorted(points))
    facets = tuple(
        (start, end, low, high, 1.0 if part_id == "50950" and start >= 2 else 0.0)
        for (start, low), (end, high) in zip(profile[:-1], profile[1:], strict=True)
    )
    return QualifiedBody(part_id, frame, facets)


def _validate_placement(placement: BrickPlacement) -> None:
    if placement.orientation_degrees not in QUARTER_TURNS:
        raise ValueError("Qualification supports only upright quarter turns.")
    if any(
        type(value) is not int or value < 0
        for value in (placement.position.x, placement.position.y, placement.position.z)
    ):
        raise ValueError("Qualification placements require a non-negative integer grid.")
    part = placement.brick_type
    if PART_BY_ID.get(part.part_id) != part:
        raise ValueError("Qualification requires the exact central catalogue record.")
    if part.part_id not in QUALIFICATION_PART_IDS and not (
        part.shape == "rectangular" and part.family in {"brick", "plate"}
    ):
        raise ValueError("Unreviewed qualification counterpart.")


def body_prisms_mm(placement: BrickPlacement) -> tuple[FloatArray, ...]:
    """Continuous collision components with the canonical quarter-turn transform."""
    _validate_placement(placement)
    part = placement.brick_type
    if part.part_id in QUALIFICATION_PART_IDS:
        body = qualified_body(part.part_id)
    else:
        body = QualifiedBody(
            part.part_id,
            PartLocalFrame(part.length_studs, part.width_studs, part.height_plates),
            (
                (
                    0.0,
                    float(part.length_studs),
                    float(part.height_plates),
                    float(part.height_plates),
                    0.0,
                ),
            ),
        )
    offset = (placement.position.x, placement.position.y, placement.position.z)
    return tuple(
        (
            np.asarray(
                [
                    rotate_part_local(tuple(p), body.frame, placement.orientation_degrees)
                    for p in prism
                ]
            )
            + offset
        )
        * MM_SCALE
        for prism in body.prisms()
    )


def body_triangles_mm(placement: BrickPlacement) -> FloatArray:
    """Closed components for inspection; shared facet walls are internal to the union."""
    return np.asarray(
        [
            prism[list(triangle)]
            for prism in body_prisms_mm(placement)
            for a, b, c, d in _FACES
            for triangle in ((a, c, b), (a, d, c))
        ]
    )


def body_bounds_mm(placement: BrickPlacement) -> tuple[Point3, Point3]:
    vertices = np.concatenate(body_prisms_mm(placement))
    return tuple(vertices.min(axis=0)), tuple(vertices.max(axis=0))


def _prisms_overlap(first: FloatArray, second: FloatArray) -> bool:
    # SAT: face normals of both convex polyhedra plus all cross-edge axes.
    # Exact axis separation accepts touching; uncertain negative gaps reject safely.
    if np.any(
        np.minimum(first.max(axis=0), second.max(axis=0))
        <= np.maximum(first.min(axis=0), second.min(axis=0))
    ):
        return False
    axes = [
        np.cross(prism[b] - prism[a], prism[c] - prism[a])
        for prism in (first, second)
        for a, b, c, _ in _FACES
    ]
    axes.extend(
        np.cross(first[b] - first[a], second[d] - second[c]) for a, b in _EDGES for c, d in _EDGES
    )
    for axis in axes:
        length = float(np.linalg.norm(axis))
        if length == 0:
            continue
        projection_a, projection_b = first @ (axis / length), second @ (axis / length)
        overlap = min(projection_a.max(), projection_b.max()) - max(
            projection_a.min(), projection_b.min()
        )
        if overlap < -SEPARATION_ROUNDOFF_MM or overlap == 0:
            return False
    return True


def bodies_overlap(first: BrickPlacement, second: BrickPlacement) -> bool:
    """Continuous positive-volume intersection of conservative nominal bodies."""
    return any(_prisms_overlap(a, b) for a in body_prisms_mm(first) for b in body_prisms_mm(second))


@cache
def local_occupancy(part_id: str, *, positive_volume: bool) -> frozenset[MicroCell]:
    """Quarter-stud/quarter-plate cells; positive coverage is not a centre test."""
    body = qualified_body(part_id)
    cells = set()
    for x in range(body.frame.length_studs * SUBDIVISIONS_PER_STUD):
        for y in range(body.frame.width_studs * SUBDIVISIONS_PER_STUD):
            for z in range(body.frame.height_plates * SUBDIVISIONS_PER_PLATE):
                if not positive_volume:
                    occupied = body.contains(
                        (
                            (x + 0.5) / SUBDIVISIONS_PER_STUD,
                            (y + 0.5) / SUBDIVISIONS_PER_STUD,
                            (z + 0.5) / SUBDIVISIONS_PER_PLATE,
                        )
                    )
                else:
                    occupied = False
                    for start, end, low, high, bottom in body.facets:
                        left = max(start, x / SUBDIVISIONS_PER_STUD)
                        right = min(end, (x + 1) / SUBDIVISIONS_PER_STUD)
                        roof = low + (high - low) * (right - start) / (end - start)
                        if (
                            left < right
                            and bottom < (z + 1) / SUBDIVISIONS_PER_PLATE
                            and z / SUBDIVISIONS_PER_PLATE < roof
                        ):
                            occupied = True
                            break
                if occupied:
                    cells.add((x, y, z))
    return frozenset(cells)


def world_occupancy(placement: BrickPlacement, *, positive_volume: bool) -> frozenset[MicroCell]:
    _validate_placement(placement)
    body = qualified_body(placement.brick_type.part_id)
    cells = set()
    for x, y, z in local_occupancy(body.part_id, positive_volume=positive_volume):
        point = (
            (x + 0.5) / SUBDIVISIONS_PER_STUD,
            (y + 0.5) / SUBDIVISIONS_PER_STUD,
            (z + 0.5) / SUBDIVISIONS_PER_PLATE,
        )
        rx, ry, rz = rotate_part_local(point, body.frame, placement.orientation_degrees)
        cells.add(
            (
                round((rx + placement.position.x) * SUBDIVISIONS_PER_STUD - 0.5),
                round((ry + placement.position.y) * SUBDIVISIONS_PER_STUD - 0.5),
                round((rz + placement.position.z) * SUBDIVISIONS_PER_PLATE - 0.5),
            )
        )
    return frozenset(cells)


def qualification_connectors(placement: BrickPlacement) -> tuple[WorldMechanicalConnector, ...]:
    """Reviewed interfaces only; existing runtime resolver deliberately stays unchanged.

    Receiver coordinates are curated from independent LDCad female snap records,
    not tube centres. Counterparts are limited by nominal_contact to existing
    verified rectangular brick/plate stock. 50950's old shadow is not qualified.
    """
    _validate_placement(placement)
    part = placement.brick_type
    if part.part_id == "50950":
        return ()
    if part.part_id in QUALIFICATION_PART_IDS:
        receivers = {
            "54200": ((0.5, 0.5, 0.0),),
            "3039": ((0.5, 0.5, 0.0), (0.5, 1.5, 0.0), (1.5, 0.5, 0.0), (1.5, 1.5, 0.0)),
            "3298": (
                (0.5, 0.5, 0.0),
                (0.5, 1.5, 0.0),
                (1.5, 0.5, 0.0),
                (1.5, 1.5, 0.0),
                (2.5, 0.5, 0.0),
                (2.5, 1.5, 0.0),
            ),
        }[part.part_id]
        studs = {
            "54200": (),
            "3039": ((1.5, 0.5, 3.0), (1.5, 1.5, 3.0)),
            "3298": ((2.5, 0.5, 3.0), (2.5, 1.5, 3.0)),
        }[part.part_id]
        local = tuple(
            MechanicalConnector(
                p,
                CanonicalDirection.NEGATIVE_Z,
                MechanicalInterfaceKind.STUD_RECEIVER,
                MechanicalProvenance.CURATED_VERIFIED,
            )
            for p in receivers
        ) + tuple(
            MechanicalConnector(
                p,
                CanonicalDirection.POSITIVE_Z,
                MechanicalInterfaceKind.MALE_STUD,
                MechanicalProvenance.SOURCE_BACKED,
            )
            for p in studs
        )
    else:
        metadata = resolve_part_mechanical_metadata(part)
        if metadata is None:
            raise ValueError("Counterpart has no verified nominal connectors.")
        local = metadata.connectors
    return tuple(
        transform_connector_to_world(c, part, placement.position, placement.orientation_degrees)
        for c in local
    )


def nominal_contact(lower: BrickPlacement, upper: BrickPlacement) -> bool:
    """Scoped vertical contact, not clutch, insertion, stability or assembly proof."""
    lower_connectors, upper_connectors = (
        qualification_connectors(lower),
        qualification_connectors(upper),
    )
    if (
        lower.brick_type.part_id in QUALIFICATION_PART_IDS
        and upper.brick_type.part_id in QUALIFICATION_PART_IDS
    ):
        return False
    return bool(
        matching_vertical_connectors(
            (c for c in lower_connectors if c.interface_kind == MechanicalInterfaceKind.MALE_STUD),
            tuple(
                c
                for c in upper_connectors
                if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
            ),
        )
    ) and not bodies_overlap(lower, upper)


def stud_clearance_boxes_mm(
    placement: BrickPlacement,
) -> tuple[tuple[WorldMechanicalConnector, FloatArray], ...]:
    """Conservative boxes around studs; contact exceptions require reviewed receivers."""
    boxes = []
    for connector in qualification_connectors(placement):
        if connector.interface_kind != MechanicalInterfaceKind.MALE_STUD:
            continue
        x, y, z = np.asarray(connector.coordinate) * MM_SCALE
        x0, x1 = x - STUD_RADIUS_MM, x + STUD_RADIUS_MM
        y0, y1 = y - STUD_RADIUS_MM, y + STUD_RADIUS_MM
        top = z + STUD_HEIGHT_MM
        boxes.append(
            (
                connector,
                np.asarray(
                    [
                        (x0, y0, z),
                        (x1, y0, z),
                        (x1, y0, top),
                        (x0, y0, top),
                        (x0, y1, z),
                        (x1, y1, z),
                        (x1, y1, top),
                        (x0, y1, top),
                    ]
                ),
            )
        )
    return tuple(boxes)


def validate_fixture(
    placements: tuple[BrickPlacement, ...], *, forbidden: tuple[BrickPlacement, ...] = ()
) -> None:
    """Controlled offline validation using existing connector types and matcher.

    Forbidden rectangular placements denote protected volume, without connectors.
    Ground is the explicit z=0 plane; an elevated component cannot ground itself.
    """
    if not placements:
        raise ValueError("Fixture must contain placements.")
    for index, placement in enumerate(placements):
        _validate_placement(placement)
        if any(bodies_overlap(placement, other) for other in placements[:index]):
            raise ValueError("Nominal body collision.")
        if any(bodies_overlap(placement, region) for region in forbidden):
            raise ValueError("Protected volume occupation.")
    for placement in placements:
        for stud, box in stud_clearance_boxes_mm(placement):
            if any(
                _prisms_overlap(box, prism)
                for region in forbidden
                for prism in body_prisms_mm(region)
            ):
                raise ValueError("Protected stud-interface volume occupation.")
            for other in placements:
                if other is placement:
                    continue
                if any(_prisms_overlap(box, prism) for prism in body_prisms_mm(other)):
                    matched = matching_vertical_connectors(
                        (stud,),
                        (
                            c
                            for c in qualification_connectors(other)
                            if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
                        ),
                    )
                    if not matched or not nominal_contact(placement, other):
                        raise ValueError("Unverified stud-interface clearance.")
    grounded: set[int] = set()
    for index in sorted(range(len(placements)), key=lambda i: placements[i].position.z):
        placement = placements[index]
        if placement.position.z == 0 or any(
            nominal_contact(placements[lower], placement) for lower in sorted(grounded)
        ):
            grounded.add(index)
        else:
            raise ValueError("No verified grounding path.")
