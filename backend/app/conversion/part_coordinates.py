"""Canonical coordinates for authoritative LDraw part-local features.

This module deliberately does not infer mechanical connections. It converts
continuous LDraw locations into the application's part-local stud/plate frame
and can recognize the standard rectangular brick/plate stud grid.
"""

from __future__ import annotations

from dataclasses import dataclass
from json import loads
from math import isclose
from pathlib import Path
from types import MappingProxyType
from typing import Literal

LDU_PER_STUD = 20.0
LDU_PER_PLATE = 8.0
STANDARD_STUD_GRID_TOLERANCE = 1e-6

Point3 = tuple[float, float, float]
LongAxis = Literal["x", "z"]

# Offsets restore source-frame coordinates after the visual importer rebases minima.
_VISUAL_OFFSETS = loads(Path(__file__).with_name("reviewed_visual_offsets.json").read_text())


def visual_offset(part_id: str) -> Point3:
    """Return the reviewed local offset; historical assets retain their existing origin."""
    values = _VISUAL_OFFSETS.get(part_id, (0.0, 0.0, 0.0))
    return (float(values[0]), float(values[1]), float(values[2]))


@dataclass(frozen=True, slots=True)
class PartLocalFrame:
    """The catalogue dimensions used by application-local placement rotation."""

    length_studs: int
    width_studs: int
    height_plates: int


@dataclass(frozen=True, slots=True)
class LDrawSourceFrame:
    """The verified mapping from one LDraw part source to application-local space."""

    part_id: str
    ldraw_id: str
    long_axis: LongAxis
    ldraw_origin_in_part_local: Point3


_LDRAW_SOURCE_FRAMES = (
    LDrawSourceFrame("3001", "3001", "x", (2.0, 1.0, 3.0)),
    LDrawSourceFrame("3009", "3009", "x", (3.0, 0.5, 3.0)),
    LDrawSourceFrame("3008", "3008", "x", (4.0, 0.5, 3.0)),
    LDrawSourceFrame("2456", "2456", "x", (3.0, 1.0, 3.0)),
    LDrawSourceFrame("3007", "3007", "x", (4.0, 1.0, 3.0)),
    LDrawSourceFrame("3666", "3666", "x", (3.0, 0.5, 1.0)),
    LDrawSourceFrame("3460", "3460", "x", (4.0, 0.5, 1.0)),
    LDrawSourceFrame("3795", "3795", "x", (3.0, 1.0, 1.0)),
    LDrawSourceFrame("3034", "3034", "x", (4.0, 1.0, 1.0)),
    LDrawSourceFrame("3002", "3002", "x", (1.5, 1.0, 3.0)),
    LDrawSourceFrame("3003", "3003", "x", (1.0, 1.0, 3.0)),
    LDrawSourceFrame("3004", "3004", "x", (1.0, 0.5, 3.0)),
    LDrawSourceFrame("3005", "3005", "x", (0.5, 0.5, 3.0)),
    LDrawSourceFrame("3010", "3010", "x", (2.0, 0.5, 3.0)),
    LDrawSourceFrame("3020", "3020", "x", (2.0, 1.0, 1.0)),
    LDrawSourceFrame("3021", "3021", "x", (1.5, 1.0, 1.0)),
    LDrawSourceFrame("3022", "3022", "x", (1.0, 1.0, 1.0)),
    LDrawSourceFrame("3023", "3023b", "x", (1.0, 0.5, 1.0)),
    LDrawSourceFrame("3024", "3024", "x", (0.5, 0.5, 1.0)),
    LDrawSourceFrame("3622", "3622", "x", (1.5, 0.5, 3.0)),
    LDrawSourceFrame("3623", "3623", "x", (1.5, 0.5, 1.0)),
    LDrawSourceFrame("3710", "3710", "x", (2.0, 0.5, 1.0)),
    LDrawSourceFrame("4286", "4286", "z", (2.5, 0.5, 3.0)),
    LDrawSourceFrame("11477", "11477", "z", (1.0, 0.5, 0.0)),
    LDrawSourceFrame("3040b", "3040b", "z", (1.5, 0.5, 3.0)),
    LDrawSourceFrame("15068", "15068", "x", (1.0, 1.0, 2.0)),
    LDrawSourceFrame("41769", "41769a", "z", (2.0, 1.0, 1.0)),
    LDrawSourceFrame("41770", "41770a", "z", (2.0, 1.0, 1.0)),
    LDrawSourceFrame("54200", "54200", "z", (0.5, 0.5, 0.0)),
    LDrawSourceFrame("3039", "3039", "z", (1.5, 1.0, 3.0)),
    LDrawSourceFrame("3037", "3037", "x", (2.0, 1.5, 3.0)),
    LDrawSourceFrame("3298", "3298", "z", (2.5, 1.0, 3.0)),
    LDrawSourceFrame("50950", "50950", "z", (1.5, 0.5, 3.0)),
    LDrawSourceFrame("93606", "93606", "z", (2.0, 1.0, 3.0)),
    LDrawSourceFrame("93273", "93273", "z", (2.0, 0.5, 0.0)),
    LDrawSourceFrame("88930", "88930", "x", (2.0, 1.0, 0.0)),
    LDrawSourceFrame("24299", "24299", "x", (1.0, 1.0, 1.0)),
    LDrawSourceFrame("24307", "24307", "x", (1.0, 1.0, 1.0)),
    LDrawSourceFrame("3941", "3941", "x", (1.0, 1.0, 3.0)),
    LDrawSourceFrame("4032", "4032a", "x", (1.0, 1.0, 1.0)),
    LDrawSourceFrame("3070b", "3070b", "x", (0.5, 0.5, 1.0)),
    LDrawSourceFrame("6141", "6141", "x", (0.5, 0.5, 1.0)),
    LDrawSourceFrame("3062b", "3062b", "x", (0.5, 0.5, 3.0)),
    LDrawSourceFrame("30357", "30357", "x", (0.5, 0.5, 1.0)),
    LDrawSourceFrame("43722", "43722a", "z", (1.5, 1.0, 1.0)),
    LDrawSourceFrame("43723", "43723a", "z", (1.5, 1.0, 1.0)),
    LDrawSourceFrame("3068b", "3068b", "x", (1.0, 1.0, 1.0)),
    LDrawSourceFrame("3069b", "3069b", "x", (1.0, 0.5, 1.0)),
    LDrawSourceFrame("14769", "14769", "x", (1.0, 1.0, 1.0)),
    LDrawSourceFrame("3063b", "3063b", "x", (0.5, 1.5, 3.0)),
    LDrawSourceFrame("3747b", "3747b", "z", (2.5, 1.0, 3.0)),
    LDrawSourceFrame("60474", "60474", "x", (2.0, 2.0, 1.0)),
    LDrawSourceFrame("98138", "98138", "x", (0.5, 0.5, 1.0)),
)

LDRAW_SOURCE_FRAME_BY_PART_ID = MappingProxyType(
    {frame.part_id: frame for frame in _LDRAW_SOURCE_FRAMES}
)


def ldraw_source_frame(part_id: str) -> LDrawSourceFrame:
    """Return the one verified LDraw source frame for a checked-in part."""
    try:
        return LDRAW_SOURCE_FRAME_BY_PART_ID[part_id]
    except KeyError as error:
        raise ValueError(f"No verified LDraw source frame for part {part_id!r}.") from error


@dataclass(frozen=True, slots=True)
class StandardStudGridPosition:
    """A location on the standard rectangular brick/plate stud grid.

    This is not a general connector type. Source-backed studs and other LEGO
    interfaces may have valid continuous canonical coordinates outside it.
    """

    x: float
    y: float
    z: int


def ldraw_to_part_local(point: Point3, source_frame: LDrawSourceFrame) -> Point3:
    """Convert a continuous LDraw point to the canonical local stud/plate frame.

    The canonical origin is the lower-left footprint corner at the part's
    bottom plane. ``x`` follows catalogue length, ``y`` follows catalogue
    width, and ``z`` increases upwards in plate units. The part-specific
    source frame explicitly locates LDraw ``(0, 0, 0)`` in that coordinate
    system; it is not inferred from visual-mesh bounds or catalogue dimensions.
    """
    ldraw_x, ldraw_y, ldraw_z = point
    origin_x, origin_y, origin_z = source_frame.ldraw_origin_in_part_local
    if source_frame.long_axis == "x":
        local_x = origin_x + ldraw_x / LDU_PER_STUD
        local_y = origin_y + ldraw_z / LDU_PER_STUD
    else:
        local_x = origin_x + ldraw_z / LDU_PER_STUD
        local_y = origin_y + ldraw_x / LDU_PER_STUD
    local_z = origin_z - ldraw_y / LDU_PER_PLATE
    return (local_x, local_y, local_z)


def part_local_to_ldraw(point: Point3, source_frame: LDrawSourceFrame) -> Point3:
    """Invert :func:`ldraw_to_part_local` without snapping or rounding."""
    local_x, local_y, local_z = point
    origin_x, origin_y, origin_z = source_frame.ldraw_origin_in_part_local
    if source_frame.long_axis == "x":
        ldraw_x = (local_x - origin_x) * LDU_PER_STUD
        ldraw_z = (local_y - origin_y) * LDU_PER_STUD
    else:
        ldraw_z = (local_x - origin_x) * LDU_PER_STUD
        ldraw_x = (local_y - origin_y) * LDU_PER_STUD
    ldraw_y = (origin_z - local_z) * LDU_PER_PLATE
    return (ldraw_x, ldraw_y, ldraw_z)


def rotate_part_local(point: Point3, frame: PartLocalFrame, orientation_degrees: int) -> Point3:
    """Rotate a local point into a placement footprint at 0/90/180/270 degrees.

    ``90`` is clockwise when viewing the XY plane from positive z.  This is the
    established placement convention used by the frontend and wedge footprint.
    """
    x, y, z = point
    if orientation_degrees == 0:
        return (x, y, z)
    if orientation_degrees == 90:
        return (y, frame.length_studs - x, z)
    if orientation_degrees == 180:
        return (frame.length_studs - x, frame.width_studs - y, z)
    if orientation_degrees == 270:
        return (frame.width_studs - y, x, z)
    raise ValueError("Part orientation must be 0, 90, 180, or 270 degrees.")


def standard_stud_grid_coordinate(point: Point3) -> StandardStudGridPosition | None:
    """Return a standard rectangular stud-grid coordinate without moving it.

    Standard rectangular brick/plate stud centers use half-integer horizontal
    coordinates and integer vertical plate planes. The tolerance is only for
    deterministic decimal LDraw values, never an instruction to snap geometry.
    """
    x, y, z = point
    snapped_x = _half_integer_if_close(x)
    snapped_y = _half_integer_if_close(y)
    snapped_z = round(z)
    if (
        snapped_x is None
        or snapped_y is None
        or not isclose(z, snapped_z, abs_tol=STANDARD_STUD_GRID_TOLERANCE)
    ):
        return None
    return StandardStudGridPosition(snapped_x, snapped_y, snapped_z)


def is_standard_stud_grid_position(point: Point3) -> bool:
    """Whether a point is on the standard rectangular brick/plate stud grid."""
    return standard_stud_grid_coordinate(point) is not None


def _half_integer_if_close(value: float) -> float | None:
    snapped = round(value - 0.5) + 0.5
    if not isclose(value, snapped, abs_tol=STANDARD_STUD_GRID_TOLERANCE):
        return None
    return snapped
