"""Milestone 4A offline bodies and nominal contacts; never fitting admission.

Bodies fill unverified hollow mould cavities. Studs are separate interfaces.
The cheese body also fills transverse corner rounding. Each longitudinal facet
is a closed convex prism; their union preserves the 50950 underside step.
See part_geometry/milestone-4a-qualification.json for source and evidence scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from math import cos, isfinite, pi, sin, sqrt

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
from app.conversion.part_coordinates import PartLocalFrame, Point3, rotate_part_local, visual_offset
from app.conversion.physical_geometry import (
    SUBDIVISIONS_PER_PLATE,
    SUBDIVISIONS_PER_STUD,
    MicroCell,
)

QUALIFICATION_PART_IDS = ("54200", "3039", "3298", "50950")
TRANSVERSE_PART_IDS = ("3037",)
ROUND_PART_IDS = ("4032", "3941")
CURVED_PART_IDS = ("93606",)
LOW_CURVED_PART_IDS = ("93273", "88930")
WEDGE_PART_IDS = ("24299", "24307")
# Explicit assembly-only identities; keep reconstruction candidate stock frozen.
M12C_PART_IDS = (
    "3070b",
    "6141",
    "3062b",
    "30357",
    "43722",
    "43723",
    "3068b",
    "3069b",
    "14769",
    "3063b",
    "3747b",
    "98138",
)
QUARTER_TURNS = (0, 90, 180, 270)
MM_SCALE = (STUD_WIDTH_MM, STUD_WIDTH_MM, PLATE_HEIGHT_MM)
# Reject uncertain sub-nanometre separation conservatively; never erase a small overlap.
SEPARATION_ROUNDOFF_MM = 1e-10
# Covers differing source/visual decimal stages (0.0000064 mm), capped at the roof.
CURVE_ROOF_PAD_PLATES = 2e-6
# Accounts for the separately authored edge/chord decimal transforms in 93606.
CURVE_93606_PAD_PLATES = 0.0001
# Bounds importer rounding in the two low curved source profiles.
LOW_CURVE_ROOF_PAD_PLATES = 0.00002
# Standard stud.dat / LDCad studC: radius 6 LDU, height 4 LDU.
STUD_RADIUS_MM = 2.4
STUD_HEIGHT_MM = 1.6
FloatArray = NDArray[np.float64]

# Source decimal vertices overshoot the nominal 20 LDU radius by under 0.00006
# stud. This circumscribed octagon bounds that overshoot as well as the circle.
ROUND_RADIUS_STUDS = 1.00006
# Exact 3063b top ring decimals reach radius 2.000120997 studs.
CORNER_3063B_OUTER_RADIUS_STUDS = 2.00013
# 3747b underside notch decimals extend 0.000053125 plate below the main plane.
INVERTED_3747B_UNDERSIDE_PAD_PLATES = 0.00006

# Vertex order for each convex longitudinal prism: near XZ loop, then far loop.
_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (0, 4))


@dataclass(frozen=True, slots=True)
class HorizontalPolygonBody:
    """Convex horizontal polygon extruded through the nominal body height.

    Components use triangular prisms with a repeated vertex so they share the
    existing SAT representation. Interior mould cavities are filled.
    """

    frame: PartLocalFrame
    polygon: tuple[tuple[float, float], ...]

    def prisms(self) -> tuple[FloatArray, ...]:
        components = []
        a = self.polygon[0]
        h = self.frame.height_plates
        for b, c in zip(self.polygon[1:-1], self.polygon[2:], strict=True):
            components.append(
                np.asarray(
                    [
                        (a[0], a[1], 0),
                        (b[0], b[1], 0),
                        (b[0], b[1], h),
                        (a[0], a[1], h),
                        (c[0], c[1], 0),
                        (c[0], c[1], 0),
                        (c[0], c[1], h),
                        (c[0], c[1], h),
                    ],
                    dtype=float,
                )
            )
        return tuple(components)


def m12c_local_prisms(part_id: str) -> tuple[FloatArray, ...]:
    """Reviewed conservative outer strata, filling only internal mould cavities."""
    frame = PartLocalFrame(1, 1, 1)
    if part_id == "3063b":
        return corner_brick_prisms()
    if part_id == "3747b":
        # Source side joins (Z=-50,Y=3) to (Z=-10,Y=24).
        # In canonical XZ the underside rises from 0 to 2.625 plates.
        # Reverse the vertical axis of a roof prism; preserve its SAT winding.
        join = (2.625 - INVERTED_3747B_UNDERSIDE_PAD_PLATES) / 1.3125
        roof = QualifiedBody(
            part_id,
            PartLocalFrame(3, 2, 3),
            (
                (0, join, 0.375 + INVERTED_3747B_UNDERSIDE_PAD_PLATES, 3, 0),
                (join, 3, 3, 3, 0),
            ),
        )
        return tuple(p[[3, 2, 1, 0, 7, 6, 5, 4]] * (1, 1, -1) + (0, 0, 3) for p in roof.prisms())
    if part_id == "98138":
        # The exact inherited stud4o opening is at Y=8, groove shoulder Y=7.
        return tuple(
            p * (1, 1, top - bottom) + (-0.5, -0.5, bottom)
            for radius, bottom, top in ((0.45, 0, 0.125), (0.5, 0.125, 1))
            for p in RoundBody(frame, radius).prisms()
        )
    if part_id == "3070b":
        # Source groove reduces the bottom 1 LDU to an 18 LDU square.
        strata = ((0.45, 0.0, 0.125), (0.5, 0.125, 1.0))
        return tuple(
            prism * (2 * radius, 2 * radius, top - bottom) + (0.5 - radius, 0.5 - radius, bottom)
            for radius, bottom, top in strata
            for prism in HorizontalPolygonBody(frame, ((0, 0), (1, 0), (1, 1), (0, 1))).prisms()
        )
    if part_id in ("3068b", "3069b"):
        # Both grooved tiles inset each edge by 1 LDU over the bottom 1 LDU.
        width = 2 if part_id == "3068b" else 1
        square = HorizontalPolygonBody(frame, ((0, 0), (1, 0), (1, 1), (0, 1)))
        return tuple(
            prism * (2 - 2 * inset, width - 2 * inset, top - bottom) + (inset, inset, bottom)
            for inset, bottom, top in ((0.05, 0.0, 0.125), (0.0, 0.125, 1.0))
            for prism in square.prisms()
        )
    if part_id == "14769":
        # Source y=7 marks the 1 LDU groove: outer radii 19/20 LDU.
        # The existing source-decimal radius pad bounds the authored rim.
        strata = ((ROUND_RADIUS_STUDS - 0.05, 0.0, 0.125), (ROUND_RADIUS_STUDS, 0.125, 1.0))
        return tuple(
            prism * (1, 1, top - bottom) + (0, 0, bottom)
            for radius, bottom, top in strata
            for prism in RoundBody(PartLocalFrame(2, 2, 1), radius).prisms()
        )
    if part_id in ("6141", "3062b"):
        # R8 lower collar, R10 outer cylinder. Heights follow the exact source planes.
        strata = (
            ((0.4, 0.0, 0.625), (0.5, 0.625, 1.0))
            if part_id == "6141"
            else ((0.4, 0.0, 0.625), (0.5, 0.625, 3.0))
        )
        return tuple(
            prism * (1, 1, top - bottom) + (-0.5, -0.5, bottom)
            for radius, bottom, top in strata
            for prism in RoundBody(frame, radius).prisms()
        )
    if part_id == "30357":
        # Circumscribed arc of radius 2 studs centred at (1, 1), clipped to
        # the two straight edges. The rounded decimal tangent intersections
        # are outward of the authored 48-segment arc, including its joins.
        polygon = (
            (0.0, 0.0),
            (3.0, 0.0),
            (3.0, 1.398),
            (2.696, 2.134),
            (2.134, 2.696),
            (1.398, 3.0),
            (0.0, 3.0),
        )
        return HorizontalPolygonBody(PartLocalFrame(3, 3, 1), polygon).prisms()
    if part_id == "43722":
        # 43722a: source Z follows the long axis; the diagonal joins (0,1) to (3,0).
        return HorizontalPolygonBody(
            PartLocalFrame(3, 2, 1), ((0, 1), (3, 0), (3, 2), (0, 2))
        ).prisms()
    if part_id == "43723":
        # 43723a reflects source X, i.e. canonical width. Keep its own identity.
        return HorizontalPolygonBody(
            PartLocalFrame(3, 2, 1), ((0, 0), (3, 0), (3, 2), (0, 1))
        ).prisms()
    raise ValueError("No M12C reviewed body.")


def corner_brick_prisms() -> tuple[FloatArray, ...]:
    """Conservative quarter annulus, retaining a bounded basal notch clearance.

    Source centre (-10,10) is canonical (0,2). The inner R20 polygon is
    conservatively inset to 0.98 studs. Twelve 7.5-degree tangent sectors
    bound the R40 outer arc. Only the interior 37.5..52.5 degree part of
    the authored notch is opened, over Y=20..24 (bottom half plate).
    """
    components: list[FloatArray] = []
    sector = pi / 24
    for index in range(12):
        a, b = index * sector, (index + 1) * sector
        middle = (a + b) / 2
        for bottom, top in ((0.0, 0.5), (0.5, 3.0)):
            radius = 1.89 if bottom == 0 and index in (5, 6) else CORNER_3063B_OUTER_RADIUS_STUDS
            # Tangent intersection encloses the authored arc; straight end
            # edges clip the tiny numerical overrun to the source frame.
            polygon = (
                (0.98 * cos(a), 2 - 0.98 * sin(a)),
                (min(2, radius * cos(a)), max(0, 2 - radius * sin(a))),
                (
                    min(2, radius / cos(sector / 2) * cos(middle)),
                    max(0, 2 - radius / cos(sector / 2) * sin(middle)),
                ),
                (min(2, radius * cos(b)), max(0, 2 - radius * sin(b))),
                (0.98 * cos(b), 2 - 0.98 * sin(b)),
            )
            components.extend(
                p * (1, 1, top - bottom) + (0, 0, bottom)
                for p in HorizontalPolygonBody(PartLocalFrame(2, 2, 1), polygon).prisms()
            )
    return tuple(components)


def wedge_body(part_id: str) -> HorizontalPolygonBody:
    """Source-footprint geometry only; this does not grant mechanical admission."""
    polygons = {
        "24299": ((0.0, 0.0), (1.0, 0.0), (1.925, 1.85), (1.925, 2.0), (0.0, 2.0)),
        "24307": ((0.075, 1.85), (1.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.075, 2.0)),
    }
    if part_id not in polygons:
        raise ValueError("No reviewed wedge footprint.")
    return HorizontalPolygonBody(PartLocalFrame(2, 2, 1), polygons[part_id])


def wedge_visual_offset(part_id: str) -> Point3:
    """Translate a rebased authored asset to its nominal source frame."""
    if part_id not in WEDGE_PART_IDS:
        raise ValueError("No reviewed wedge visual offset.")
    return visual_offset(part_id)


def wedge_prisms_mm(placement: BrickPlacement) -> tuple[FloatArray, ...]:
    """Geometry-only world prisms; wedge connector admission remains disabled."""
    part = placement.brick_type
    if PART_BY_ID.get(part.part_id) != part:
        raise ValueError("Qualification requires the exact central catalogue record.")
    if placement.orientation_degrees not in QUARTER_TURNS:
        raise ValueError("Qualification supports only upright quarter turns.")
    if any(
        type(v) is not int or v < 0
        for v in (placement.position.x, placement.position.y, placement.position.z)
    ):
        raise ValueError("Qualification placements require a non-negative integer grid.")
    body = wedge_body(part.part_id)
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


@cache
def wedge_local_coverage(part_id: str) -> frozenset[MicroCell]:
    """Positive intersection with the conservative polygon, not actual material."""
    body = wedge_body(part_id)
    box = QualifiedBody("cell", PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 4
    prisms = body.prisms()
    return frozenset(
        (x, y, z)
        for x in range(8)
        for y in range(8)
        for z in range(4)
        if any(_prisms_overlap(box + (x / 4, y / 4, z / 4), prism) for prism in prisms)
    )


@dataclass(frozen=True, slots=True)
class RoundBody:
    """Circumscribed octagonal prism; internal cavities are conservatively filled."""

    frame: PartLocalFrame
    radius: float = ROUND_RADIUS_STUDS

    def prisms(self) -> tuple[FloatArray, ...]:
        r = self.radius
        corner = (sqrt(2) - 1) * r
        strips = (
            (1 - r, 1 - corner, 1 - corner, 1 - r, 1 + corner, 1 + r),
            (1 - corner, 1 + corner, 1 - r, 1 - r, 1 + r, 1 + r),
            (1 + corner, 1 + r, 1 - r, 1 - corner, 1 + r, 1 + corner),
        )
        h = self.frame.height_plates
        return tuple(
            np.asarray(
                [
                    (a, c, 0),
                    (b, d, 0),
                    (b, d, h),
                    (a, c, h),
                    (a, e, 0),
                    (b, f, 0),
                    (b, f, h),
                    (a, e, h),
                ],
                dtype=float,
            )
            for a, b, c, d, e, f in strips
        )


@dataclass(frozen=True, slots=True)
class QualifiedBody:
    part_id: str
    frame: PartLocalFrame
    # x0, x1, roof0, roof1, bottom, in local stud/plate units.
    facets: tuple[tuple[float, float, float, float, float], ...]
    transverse: bool = False

    @property
    def volume_mm3(self) -> float:
        return (
            sum(
                (end - start) * ((low + high) / 2 - bottom)
                for start, end, low, high, bottom in self.facets
            )
            * (self.frame.length_studs if self.transverse else self.frame.width_studs)
            * STUD_WIDTH_MM**2
            * PLATE_HEIGHT_MM
        )

    def contains(self, point: Point3) -> bool:
        x, y, z = point
        if not all(isfinite(value) for value in point):
            raise ValueError("Body query must be finite.")
        if self.transverse:
            x, y = y, x
        span = self.frame.length_studs if self.transverse else self.frame.width_studs
        return 0 <= y <= span and any(
            start <= x <= end and bottom <= z <= low + (high - low) * (x - start) / (end - start)
            for start, end, low, high, bottom in self.facets
        )

    def prisms(self) -> tuple[FloatArray, ...]:
        span = self.frame.length_studs if self.transverse else self.frame.width_studs
        prisms = tuple(
            np.asarray(
                [(start, 0, bottom), (end, 0, bottom), (end, 0, high), (start, 0, low)]
                + [
                    (start, span, bottom),
                    (end, span, bottom),
                    (end, span, high),
                    (start, span, low),
                ],
                dtype=float,
            )
            for start, end, low, high, bottom in self.facets
        )
        # Swap and reverse the loops to preserve the prism's outward winding.
        if self.transverse:
            return tuple(prism[[4, 5, 6, 7, 0, 1, 2, 3]][:, [1, 0, 2]] for prism in prisms)
        return prisms


@cache
def qualified_body(part_id: str) -> QualifiedBody:
    """Explicitly reviewed source variants, not a catalogue fallback."""
    if (
        part_id
        not in QUALIFICATION_PART_IDS + CURVED_PART_IDS + TRANSVERSE_PART_IDS + LOW_CURVED_PART_IDS
    ):
        raise ValueError(f"No Milestone 4A body for {part_id!r}.")
    part = PART_BY_ID[part_id]
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    profile: tuple[tuple[float, float], ...]
    if part_id == "88930":
        transverse_points = (
            (0.0, 0.5),
            (0.2782, 0.941447),
            (0.5858, 1.313736),
            (0.9176, 1.610336),
            (1.268, 1.825452),
            (1.6308, 1.95655),
            (2.0, 2.000008),
        )
        return QualifiedBody(
            part_id,
            frame,
            tuple(
                (a, b, za + LOW_CURVE_ROOF_PAD_PLATES, zb + LOW_CURVE_ROOF_PAD_PLATES, 0.0)
                for (a, za), (b, zb) in zip(
                    transverse_points[:-1], transverse_points[1:], strict=True
                )
            ),
            True,
        )
    if part_id == "93273":
        # Decimal vertices from the transformed 48/1-4cyli source, padded to
        # cover importer rounding. Split at both raised-underside boundaries.
        left = (
            (0.0, 0.5),
            (0.2782, 0.941459),
            (0.5858, 1.313748),
            (0.9176, 1.610348),
            (1.268, 1.825464),
            (1.6308, 1.956562),
            (2.0, 2.00002),
        )
        points = list(left) + [(4 - x, z) for x, z in reversed(left[:-1])]
        for split in (1.0, 3.0):
            for (a, za), (b, zb) in zip(points[:-1], points[1:], strict=True):
                if a < split < b:
                    points.append((split, za + (zb - za) * (split - a) / (b - a)))
                    points.sort()
                    break
        return QualifiedBody(
            part_id,
            frame,
            tuple(
                (
                    a,
                    b,
                    za + LOW_CURVE_ROOF_PAD_PLATES,
                    zb + LOW_CURVE_ROOF_PAD_PLATES,
                    1.0 if 1 <= a < 3 else 0.0,
                )
                for (a, za), (b, zb) in zip(points[:-1], points[1:], strict=True)
            ),
        )
    if part_id == "93606":
        curve_93606 = (
            (0.866, 0.5),
            (0.9239, 0.3827),
            (0.9659, 0.2588),
            (0.9914, 0.1305),
            (1.0, 0.0),
        )
        points = sorted(
            (4 - 8 * sine, min(3.0, 3 - 149.253 * (1 - cosine) / 8 + CURVE_93606_PAD_PLATES))
            for cosine, sine in curve_93606
        )
        for step in (2.0, 3.0):
            for (start, low), (end, high) in zip(points[:-1], points[1:], strict=True):
                if start < step < end:
                    points.append((step, low + (high - low) * (step - start) / (end - start)))
                    points.sort()
                    break
        stepped_facets = []
        for (start, low), (end, high) in zip(points[:-1], points[1:], strict=True):
            if start < 2:
                bottom = 0.0
            elif start < 3:
                bottom = 1.0
            else:
                bottom = 2.0
            stepped_facets.append((start, end, low, high, bottom))
        return QualifiedBody(part_id, frame, tuple(stepped_facets))
    if part_id == "3037":
        return QualifiedBody(part_id, frame, ((0, 1, 0.5, 3, 0), (1, 2, 3, 3, 0)), True)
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
    if (
        part.part_id
        not in QUALIFICATION_PART_IDS
        + ROUND_PART_IDS
        + CURVED_PART_IDS
        + WEDGE_PART_IDS
        + TRANSVERSE_PART_IDS
        + LOW_CURVED_PART_IDS
        + M12C_PART_IDS
        and not (part.shape == "rectangular" and part.family in {"brick", "plate"})
    ):
        raise ValueError("Unreviewed qualification counterpart.")


def body_prisms_mm(placement: BrickPlacement) -> tuple[FloatArray, ...]:
    """Continuous collision components with the canonical quarter-turn transform."""
    _validate_placement(placement)
    part = placement.brick_type
    if part.part_id in WEDGE_PART_IDS:
        return wedge_prisms_mm(placement)
    if part.part_id in M12C_PART_IDS:
        frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
        offset = (placement.position.x, placement.position.y, placement.position.z)
        return tuple(
            (
                np.asarray(
                    [
                        rotate_part_local(tuple(v), frame, placement.orientation_degrees)
                        for v in prism
                    ]
                )
                + offset
            )
            * MM_SCALE
            for prism in m12c_local_prisms(part.part_id)
        )
    body: RoundBody | QualifiedBody
    if part.part_id in ROUND_PART_IDS:
        body = RoundBody(PartLocalFrame(part.length_studs, part.width_studs, part.height_plates))
    elif (
        part.part_id
        in QUALIFICATION_PART_IDS + CURVED_PART_IDS + TRANSVERSE_PART_IDS + LOW_CURVED_PART_IDS
    ):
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
    if part_id in ("43722", "43723"):
        # Exact integer quarter-cell test of y >= 1 - x/3 for the right
        # wing. The left wing mirrors cell indices across the width. Strict
        # inequality excludes zero-area touches at the diagonal, so reflected
        # cells cannot differ merely because of floating-point SAT roundoff.
        length = 3 * SUBDIVISIONS_PER_STUD
        width = 2 * SUBDIVISIONS_PER_STUD
        return frozenset(
            (x, y if part_id == "43722" else width - 1 - y, z)
            for x in range(length)
            for y in range(width)
            for z in range(SUBDIVISIONS_PER_PLATE)
            if x + 1 + 3 * (y + 1) > length
        )
    if part_id in M12C_PART_IDS and part_id != "14769":
        part = PART_BY_ID[part_id]
        box = QualifiedBody("cell", PartLocalFrame(1, 1, 1), ((0, 1, 1, 1, 0),)).prisms()[0] / 4
        prisms = m12c_local_prisms(part_id)
        return frozenset(
            (x, y, z)
            for x in range(part.length_studs * 4)
            for y in range(part.width_studs * 4)
            for z in range(part.height_plates * 4)
            if any(_prisms_overlap(box + (x / 4, y / 4, z / 4), prism) for prism in prisms)
        )
    if part_id in WEDGE_PART_IDS:
        # Both modes reserve the conservative polygon until exact material is reviewed.
        return wedge_local_coverage(part_id)
    if part_id in ROUND_PART_IDS or part_id == "14769":
        part = PART_BY_ID[part_id]
        round_body = RoundBody(
            PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
        )
        cells: set[MicroCell] = set()
        r = round_body.radius
        for x in range(-1, 9):
            for y in range(-1, 9):
                # For the round tile the lower groove is shorter than a cell;
                # every z cell intersects the larger stratum. Reserve its rim.
                if positive_volume or part_id == "14769":
                    # Minimum distance to each octagon half-plane over this cell.
                    dx = max(0.0, abs((x + 0.5) / 4 - 1) - 0.125)
                    dy = max(0.0, abs((y + 0.5) / 4 - 1) - 0.125)
                else:
                    dx, dy = abs((x + 0.5) / 4 - 1), abs((y + 0.5) / 4 - 1)
                if dx < r and dy < r and dx + dy < sqrt(2) * r:
                    cells.update((x, y, z) for z in range(part.height_plates * 4))
        return frozenset(cells)
    body = qualified_body(part_id)
    cells = set()
    height = body.frame.height_plates * SUBDIVISIONS_PER_PLATE
    if positive_volume and part_id in LOW_CURVED_PART_IDS:
        # Include the authored decimal overrun only where a padded facet reaches it.
        height += 1
    for x in range(body.frame.length_studs * SUBDIVISIONS_PER_STUD):
        for y in range(body.frame.width_studs * SUBDIVISIONS_PER_STUD):
            for z in range(height):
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
                        coordinate = y if body.transverse else x
                        left = max(start, coordinate / SUBDIVISIONS_PER_STUD)
                        right = min(end, (coordinate + 1) / SUBDIVISIONS_PER_STUD)
                        upper_at = right if high >= low else left
                        roof = low + (high - low) * (upper_at - start) / (end - start)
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
    part = placement.brick_type
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    cells = set()
    for x, y, z in local_occupancy(part.part_id, positive_volume=positive_volume):
        point = (
            (x + 0.5) / SUBDIVISIONS_PER_STUD,
            (y + 0.5) / SUBDIVISIONS_PER_STUD,
            (z + 0.5) / SUBDIVISIONS_PER_PLATE,
        )
        rx, ry, rz = rotate_part_local(point, frame, placement.orientation_degrees)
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
    if (
        part.part_id
        in QUALIFICATION_PART_IDS
        + ROUND_PART_IDS
        + CURVED_PART_IDS
        + WEDGE_PART_IDS
        + M12C_PART_IDS
    ):
        receivers = {
            "3063b": ((1.5, 1.5, 0), (0.5, 0.5, 0)),
            "3747b": ((2.5, 0.5, 0), (2.5, 1.5, 0)),
            "98138": ((0.5, 0.5, 0),),
            # The older s/43722s01 shadow has the same numeric records as the
            # renamed authored subpart. Three on the straight row, one at the wide end.
            "43722": ((0.5, 1.5, 0), (1.5, 1.5, 0), (2.5, 1.5, 0), (2.5, 0.5, 0)),
            "43723": ((0.5, 0.5, 0), (1.5, 0.5, 0), (2.5, 0.5, 0), (2.5, 1.5, 0)),
            # Inherited Shadow grids; central and barrel snaps are disabled.
            "3068b": ((0.5, 0.5, 0), (0.5, 1.5, 0), (1.5, 0.5, 0), (1.5, 1.5, 0)),
            "3069b": ((0.5, 0.5, 0), (1.5, 0.5, 0)),
            "14769": ((0.5, 0.5, 0), (0.5, 1.5, 0), (1.5, 0.5, 0), (1.5, 1.5, 0)),
            "3070b": ((0.5, 0.5, 0.0),),
            "6141": ((0.5, 0.5, 0.0),),
            "3062b": ((0.5, 0.5, 0.0),),
            "30357": tuple(
                (x + 0.5, y + 0.5, 0.0) for x in range(3) for y in range(3) if (x, y) != (2, 2)
            ),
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
            "4032": ((0.5, 0.5, 0.0), (0.5, 1.5, 0.0), (1.5, 0.5, 0.0), (1.5, 1.5, 0.0)),
            "3941": ((0.5, 0.5, 0.0), (0.5, 1.5, 0.0), (1.5, 0.5, 0.0), (1.5, 1.5, 0.0)),
            "93606": ((0.5, 0.5, 0.0), (0.5, 1.5, 0.0), (1.5, 0.5, 0.0), (1.5, 1.5, 0.0)),
            "24299": ((0.5, 0.5, 0.0), (0.5, 1.5, 0.0)),
            "24307": ((1.5, 0.5, 0.0), (1.5, 1.5, 0.0)),
        }[part.part_id]
        studs = {
            "3063b": ((1.5, 1.5, 3), (0.5, 0.5, 3)),
            "3747b": tuple((x + 0.5, y + 0.5, 3) for x in range(3) for y in range(2)),
            "98138": (),
            # Only the authored straight-row stud group exists on top.
            "43722": ((0.5, 1.5, 1), (1.5, 1.5, 1), (2.5, 1.5, 1)),
            "43723": ((0.5, 0.5, 1), (1.5, 0.5, 1), (2.5, 0.5, 1)),
            "3068b": (),
            "3069b": (),
            "14769": (),
            "3070b": (),
            "6141": ((0.5, 0.5, 1.0),),
            "3062b": ((0.5, 0.5, 3.0),),
            "30357": tuple(
                (x + 0.5, y + 0.5, 1.0) for x in range(3) for y in range(3) if (x, y) != (2, 2)
            ),
            "54200": (),
            "3039": ((1.5, 0.5, 3.0), (1.5, 1.5, 3.0)),
            "3298": ((2.5, 0.5, 3.0), (2.5, 1.5, 3.0)),
            "4032": ((0.5, 0.5, 1.0), (0.5, 1.5, 1.0), (1.5, 0.5, 1.0), (1.5, 1.5, 1.0)),
            "3941": ((0.5, 0.5, 3.0), (0.5, 1.5, 3.0), (1.5, 0.5, 3.0), (1.5, 1.5, 3.0)),
            "93606": (),
            "24299": ((0.5, 0.5, 1.0), (0.5, 1.5, 1.0)),
            "24307": ((1.5, 0.5, 1.0), (1.5, 1.5, 1.0)),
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
        lower.brick_type.part_id
        in QUALIFICATION_PART_IDS
        + ROUND_PART_IDS
        + CURVED_PART_IDS
        + WEDGE_PART_IDS
        + TRANSVERSE_PART_IDS
        + LOW_CURVED_PART_IDS
        + M12C_PART_IDS
        and upper.brick_type.part_id
        in QUALIFICATION_PART_IDS
        + ROUND_PART_IDS
        + CURVED_PART_IDS
        + WEDGE_PART_IDS
        + TRANSVERSE_PART_IDS
        + LOW_CURVED_PART_IDS
        + M12C_PART_IDS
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
