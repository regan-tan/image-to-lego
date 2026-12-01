"""M6A.1 compatibility bodies, separate from frozen historical approximations.

Only 3040b and 4286 are reviewed here. Hollow recesses are filled; studs remain
separate clearance volumes. Specialised pairs cannot supply mechanical support.
Historical rectangular attachments retain their existing upright contact scope.
"""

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
SPECIALISED_IDS = HISTORICAL_IDS | frozenset(q.QUALIFICATION_PART_IDS)


def _validate_placement(placement: BrickPlacement) -> None:
    if placement.brick_type.part_id not in HISTORICAL_IDS:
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
    if placement.brick_type.part_id not in HISTORICAL_IDS:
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


def qualification_connectors(placement: BrickPlacement) -> tuple[WorldMechanicalConnector, ...]:
    _validate_placement(placement)
    if placement.brick_type.part_id in HISTORICAL_IDS:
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
    if placement.brick_type.part_id not in HISTORICAL_IDS:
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
