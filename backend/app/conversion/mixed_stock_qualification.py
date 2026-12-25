"""M6A.1 compatibility bodies, separate from frozen historical approximations.

3040b, 4286 and the exact authored 11477 variant are reviewed here. Hollow
recesses are filled; studs remain separate clearance volumes.
Specialised pairs cannot supply mechanical support.
Historical rectangular attachments retain their existing upright contact scope.
"""

from functools import cache

import numpy as np

from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement
from app.conversion.mechanical_connectors import (
    MechanicalInterfaceKind,
    WorldMechanicalConnector,
    matching_vertical_connectors,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.v84_parts import _world_interfaces

HISTORICAL_IDS = frozenset(("3040b", "4286"))
CURVED_IDS = frozenset(("11477",))
COMPATIBLE_HISTORICAL_IDS = HISTORICAL_IDS | CURVED_IDS
SPECIALISED_IDS = COMPATIBLE_HISTORICAL_IDS | frozenset(
    q.QUALIFICATION_PART_IDS
    + q.ROUND_PART_IDS
    + q.CURVED_PART_IDS
    + q.WEDGE_PART_IDS
    + q.TRANSVERSE_PART_IDS
    + q.LOW_CURVED_PART_IDS
    + q.M12C_PART_IDS
)


@cache
def curved_body() -> q.QualifiedBody:
    """11477's decimal authored facets, filling cavities but preserving the step.

    The source's tiny roof overshoot is retained, not clipped to catalogue height.
    The historical trigonometric approximation remains a separate scoring contract.
    """
    primitive = (
        (1.0, 0.0),
        (0.9914, 0.1305),
        (0.9659, 0.2588),
        (0.9239, 0.3827),
        (0.8660, 0.5),
        (0.7934, 0.6088),
        (0.7071, 0.7071),
    )
    points = [
        (
            round(2 - 2 * c + 2 * s, 6),
            max(0.5, (28.9719 * (c + s) - 24.972) / 8) + q.CURVE_ROOF_PAD_PLATES,
        )
        for c, s in primitive
    ]
    for (start, low), (end, high) in zip(points[:-1], points[1:], strict=True):
        if start < 1 < end:
            points.append((1.0, low + (high - low) * (1 - start) / (end - start)))
            break
    points.sort()
    return q.QualifiedBody(
        "11477",
        PartLocalFrame(2, 1, 2),
        tuple(
            (start, end, low, high, 1.0 if start >= 1 else 0.0)
            for (start, low), (end, high) in zip(points[:-1], points[1:], strict=True)
        ),
    )


def _validate_placement(placement: BrickPlacement) -> None:
    if placement.brick_type.part_id not in COMPATIBLE_HISTORICAL_IDS:
        q._validate_placement(placement)
        return
    if (
        placement.brick_type != PART_BY_ID[placement.brick_type.part_id]
        or placement.orientation_degrees not in q.QUARTER_TURNS
        or any(type(v) is not int or v < 0 for v in position_coordinates(placement))
    ):
        raise ValueError("Invalid historical compatibility identity or pose.")


def position_coordinates(placement: BrickPlacement) -> tuple[int, int, int]:
    return placement.position.x, placement.position.y, placement.position.z


def body_prisms_mm(placement: BrickPlacement) -> tuple[q.FloatArray, ...]:
    if placement.brick_type.part_id not in COMPATIBLE_HISTORICAL_IDS:
        return q.body_prisms_mm(placement)
    _validate_placement(placement)
    part = placement.brick_type
    # Authored toe is 4 LDU above bottom; plateau starts 20 LDU from back.
    # 3040b.dat and 4286.dat sloped faces give these exact nominal vertices.
    run = part.length_studs - 1
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    body = q.QualifiedBody(
        part.part_id,
        frame,
        ((0.0, float(run), 0.5, 3.0, 0.0), (float(run), float(run + 1), 3.0, 3.0, 0.0)),
    )
    if part.part_id in CURVED_IDS:
        body = curved_body()
    return tuple(
        (
            np.asarray(
                [rotate_part_local(tuple(p), frame, placement.orientation_degrees) for p in prism]
            )
            + position_coordinates(placement)
        )
        * q.MM_SCALE
        for prism in body.prisms()
    )


def bodies_overlap(first: BrickPlacement, second: BrickPlacement) -> bool:
    return any(
        q._prisms_overlap(a, b) for a in body_prisms_mm(first) for b in body_prisms_mm(second)
    )


def curved_permission_cells(placement: BrickPlacement) -> frozenset[tuple[int, int, int]]:
    """Reserve the full curved envelope, including the decimal roof fringe."""
    if placement.brick_type.part_id not in CURVED_IDS:
        raise ValueError("No reviewed curved permission envelope.")
    vertices = np.concatenate(body_prisms_mm(placement))
    low = np.floor(vertices.min(0) / q.MM_SCALE * 4).astype(int)
    high = np.ceil(vertices.max(0) / q.MM_SCALE * 4).astype(int)
    return frozenset(
        (x, y, z)
        for x in range(low[0], high[0])
        for y in range(low[1], high[1])
        for z in range(low[2], high[2])
    )


def qualification_connectors(placement: BrickPlacement) -> tuple[WorldMechanicalConnector, ...]:
    _validate_placement(placement)
    if placement.brick_type.part_id in COMPATIBLE_HISTORICAL_IDS:
        # Only the historical planar low-row receiver is carried forward.
        # LDCad s/11477s01 R 6 4 corroborates it; raised receivers are not enabled.
        studs, receivers = _world_interfaces(placement)
        return studs + receivers
    return q.qualification_connectors(placement)


def nominal_contact(lower: BrickPlacement, upper: BrickPlacement) -> bool:
    if all(p.brick_type.part_id in SPECIALISED_IDS for p in (lower, upper)):
        return False
    return bool(
        matching_vertical_connectors(
            (
                c
                for c in qualification_connectors(lower)
                if c.interface_kind == MechanicalInterfaceKind.MALE_STUD
            ),
            tuple(
                c
                for c in qualification_connectors(upper)
                if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
            ),
        )
    ) and not bodies_overlap(lower, upper)


def stud_clearance_boxes_mm(
    placement: BrickPlacement,
) -> tuple[tuple[WorldMechanicalConnector, q.FloatArray], ...]:
    if placement.brick_type.part_id not in COMPATIBLE_HISTORICAL_IDS:
        return q.stud_clearance_boxes_mm(placement)
    boxes = []
    for stud in qualification_connectors(placement):
        if stud.interface_kind != MechanicalInterfaceKind.MALE_STUD:
            continue
        x, y, z = np.asarray(stud.coordinate) * q.MM_SCALE
        radius = q.STUD_RADIUS_MM
        box = q.QualifiedBody(
            "stud", PartLocalFrame(1, 1, 1), ((0.0, 1.0, 1.0, 1.0, 0.0),)
        ).prisms()[0]
        box = box * (2 * radius, 2 * radius, q.STUD_HEIGHT_MM) + (x - radius, y - radius, z)
        boxes.append((stud, box))
    return tuple(boxes)


def validate_fixture(placements: tuple[BrickPlacement, ...]) -> None:
    """Rebuild the whole conservative assembly, without trusting a local pair."""
    if not placements:
        raise ValueError("Fixture must contain placements.")
    for i, placement in enumerate(placements):
        _validate_placement(placement)
        if placement.brick_type.part_id == "50950":
            raise ValueError("50950 remains unqualified.")
        if any(bodies_overlap(placement, other) for other in placements[:i]):
            raise ValueError("Nominal body collision.")
        for stud, box in stud_clearance_boxes_mm(placement):
            for other in placements:
                if other is placement:
                    continue
                if any(q._prisms_overlap(box, prism) for prism in body_prisms_mm(other)):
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
    for i in sorted(range(len(placements)), key=lambda k: placements[k].position.z):
        p = placements[i]
        if p.position.z == 0 or any(nominal_contact(placements[j], p) for j in grounded):
            grounded.add(i)
        else:
            raise ValueError("No verified grounding path.")
