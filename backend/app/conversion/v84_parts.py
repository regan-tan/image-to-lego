"""Reviewed upright profiles and vertical interfaces for the offline V8.4 catalogue."""

from functools import cache

import numpy as np

from app.conversion import core
from app.conversion.buildability import directly_supports
from app.conversion.connector_evidence import CanonicalDirection
from app.conversion.mechanical_connectors import (
    MechanicalInterfaceKind,
    MechanicalProvenance,
    WorldMechanicalConnector,
    matching_vertical_connectors,
    resolve_part_mechanical_metadata,
    transform_connector_to_world,
)
from app.conversion.part_catalogue import PART_BY_ID, LegoPart
from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.part_geometry import load_part_geometry

CURVES = ("11477", "15068")
REGULAR_SLOPE = "3040b"
EXTRA_PART_IDS = (*CURVES, REGULAR_SLOPE)

# The additional stock is visible to V8.4 only. Manufacture evidence and the
# source transformations are recorded in the V8.4 report.
EXTRA_PARTS = {
    "11477": LegoPart(
        "11477",
        "Slope Brick Curved 2 x 1",
        "curved_slope",
        1,
        2,
        2,
        shape="curved_slope_2x1",
        geometry_asset="11477",
        ldraw_id="11477",
        bricklink_id="11477",
        verified_color_ids=frozenset(("ldraw:0", "ldraw:15", "ldraw:19", "ldraw:70", "ldraw:71")),
    ),
    "15068": PART_BY_ID["15068"],
    "3040b": LegoPart(
        "3040b",
        "Slope Brick 45 2 x 1",
        "slope_45",
        1,
        2,
        3,
        shape="slope_45_2x1",
        geometry_asset="3040b",
        ldraw_id="3040b",
        bricklink_id="3040",
        verified_color_ids=frozenset(("ldraw:0", "ldraw:15", "ldraw:19", "ldraw:71")),
    ),
}


@cache
def eligible_extra_parts() -> dict[str, LegoPart]:
    return {key: part for key, part in EXTRA_PARTS.items() if load_part_geometry(key)}


@cache
def _profile(part_id: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return longitudinal facet breaks and plate heights from the LDraw exterior."""
    if part_id == REGULAR_SLOPE:
        return np.array((0, 1, 2)), np.array((0.5, 3, 3)), np.array((0, 0))

    # The two curves share the same transformed 48/1-8cyli primitive. Use
    # its six 7.5-degree facets, adding the break at the raised underside.
    angle = np.linspace(0, np.pi / 4, 7)
    projected = np.cos(angle) + np.sin(angle)
    distance = 2 * (1 - np.cos(angle) + np.sin(angle))
    distance[0], distance[-1] = 0, 2
    roof = (28.9719 * projected - 24.972) / 8
    roof[0], roof[-1] = 0.5, 2
    joint = int(np.searchsorted(distance, 1))
    roof = np.insert(roof, joint, np.interp(1, distance, roof))
    distance = np.insert(distance, joint, 1)
    return distance, roof, (distance[:-1] >= 1).astype(int)


@cache
def extra_body_triangles(part_id: str) -> np.ndarray:
    """Closed exterior skin, filling clutch recesses and omitting connector studs."""
    breaks, roof, bottom = _profile(part_id)
    width = EXTRA_PARTS[part_id].width_studs
    triangles: list[tuple[tuple[float, float, float], ...]] = []

    def quad(
        a: tuple[float, float, float],
        b: tuple[float, float, float],
        c: tuple[float, float, float],
        d: tuple[float, float, float],
    ) -> None:
        triangles.extend(((a, b, c), (a, c, d)))

    for i, (x, end, z) in enumerate(zip(breaks[:-1], breaks[1:], bottom, strict=True)):
        top, end_top = roof[i : i + 2]
        quad((x, 0, top), (end, 0, end_top), (end, width, end_top), (x, width, top))
        quad((x, width, z), (end, width, z), (end, 0, z), (x, 0, z))
        for side in (0, width):
            lower = (x, side, z)
            wall = [(end, side, z)]
            if i + 1 < len(bottom) and bottom[i + 1] > z:
                wall.append((end, side, bottom[i + 1]))
            wall.extend(((end, side, end_top), (x, side, top)))
            for a, b in zip(wall[:-1], wall[1:], strict=True):
                triangles.append((lower, a, b) if side == 0 else (lower, b, a))
        if i and z > bottom[i - 1]:
            low = bottom[i - 1]
            quad((x, 0, low), (x, width, low), (x, width, z), (x, 0, z))
    quad((0, width, bottom[0]), (0, 0, bottom[0]), (0, 0, roof[0]), (0, width, roof[0]))
    quad((2, 0, bottom[-1]), (2, width, bottom[-1]), (2, width, roof[-1]), (2, 0, roof[-1]))
    body = np.asarray(triangles)
    if part_id == "15068":  # This existing asset's longitudinal axis is canonical +Y.
        body = body[:, ::-1, :][..., [1, 0, 2]]
    return body


@cache
def extra_cells(part_id: str, angle: int, *, positive_volume: bool) -> np.ndarray:
    breaks, roof, bottom = _profile(part_id)
    part = EXTRA_PARTS[part_id]
    shift = 1 if positive_volume else 0.5
    ceiling = np.interp(np.arange(2) + shift, breaks, roof)
    floor = bottom[np.searchsorted(breaks, np.arange(2) + 0.5, side="right") - 1]
    level = np.arange(part.height_plates) + (0 if positive_volume else 0.5)
    cells = (level < ceiling[:, None]) & (level >= floor[:, None])
    cells = np.broadcast_to(cells[:, None, :], (2, part.width_studs, part.height_plates))
    if part_id == "15068":
        cells = cells.swapaxes(0, 1)
    return np.rot90(cells, -(angle // 90), axes=(0, 1))


def v84_supports(lower: core.BrickPlacement, upper: core.BrickPlacement) -> bool:
    if lower.position.z + lower.brick_type.height_plates != upper.position.z:
        return False
    if not ({lower.brick_type.part_id, upper.brick_type.part_id} & set(EXTRA_PART_IDS)):
        return directly_supports(lower, upper)
    studs, _ = _world_interfaces(lower)
    _, receivers = _world_interfaces(upper)
    return bool(matching_vertical_connectors(studs, receivers))


def _world_interfaces(
    placement: core.BrickPlacement,
) -> tuple[tuple[WorldMechanicalConnector, ...], tuple[WorldMechanicalConnector, ...]]:
    part = placement.brick_type
    if part.part_id not in EXTRA_PART_IDS:
        metadata = resolve_part_mechanical_metadata(part)
        if metadata is None:
            return (), ()
        connectors = tuple(
            transform_connector_to_world(c, part, placement.position, placement.orientation_degrees)
            for c in metadata.connectors
        )
        return (
            tuple(c for c in connectors if c.interface_kind == MechanicalInterfaceKind.MALE_STUD),
            tuple(
                c for c in connectors if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
            ),
        )

    # Curved caps admit only the planar low-row receivers. Their recessed row is
    # outside the full-envelope support rule. The apparent cylinders are underside
    # tubes, with no usable upward studs. 3040b has two bottom receivers and one stud.
    receivers = {
        "11477": ((0.5, 0.5, 0.0),),
        "15068": ((0.5, 0.5, 0.0), (1.5, 0.5, 0.0)),
        "3040b": ((0.5, 0.5, 0.0), (1.5, 0.5, 0.0)),
    }[part.part_id]
    studs = ((1.5, 0.5, 3.0),) if part.part_id == REGULAR_SLOPE else ()
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    position = placement.position

    def world(
        coordinates: tuple[tuple[float, float, float], ...], *, male: bool
    ) -> tuple[WorldMechanicalConnector, ...]:
        result = []
        for coordinate in coordinates:
            x, y, z = rotate_part_local(coordinate, frame, placement.orientation_degrees)
            result.append(
                WorldMechanicalConnector(
                    (x + position.x, y + position.y, z + position.z),
                    CanonicalDirection.POSITIVE_Z if male else CanonicalDirection.NEGATIVE_Z,
                    MechanicalInterfaceKind.MALE_STUD
                    if male
                    else MechanicalInterfaceKind.STUD_RECEIVER,
                    MechanicalProvenance.SOURCE_BACKED
                    if male
                    else MechanicalProvenance.CURATED_VERIFIED,
                )
            )
        return tuple(result)

    return world(studs, male=True), world(receivers, male=False)
