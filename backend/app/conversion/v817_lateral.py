"""Narrow, offline anchoring contract for two side-stud brick configurations."""

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations, product

import numpy as np

from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v88_fixture import (
    BUCKET,
    DOWN,
    STUD_DEPTH_LDU,
    STUD_RADIUS_LDU,
    UP,
    Box,
    Connector,
)
from app.conversion.v88_pose import LDRAW_X_TO_LOCAL, UPRIGHT, PhysicalPlacement, Vector, compose
from app.conversion.v89_local import legacy_box, legacy_connectors
from app.conversion.v810_reconstruction import SIDEWAYS
from app.conversion.v817_screening import ADAPTERS, CAP_BODIES

SIDE = (0, -1, 0)
SUPPORTED_ADAPTERS = frozenset(("87087", "4070"))
MAX_RETAINED_NEIGHBORS = 96
BRICK_TOP: Vector = (10, 10, 24)
BRICK_BOTTOM: Vector = (10, 10, 0)


@dataclass(frozen=True, slots=True)
class ContactPart:
    part_id: str
    bodies: tuple[Box, ...]
    connectors: tuple[Connector, ...]
    upright_rectangular: bool = False


def stud_sweep(stud: Connector) -> Box:
    dimensions = tuple(zip(stud.position, stud.direction, strict=True))
    a, b, c = (
        (min(point, point + axis * STUD_DEPTH_LDU), max(point, point + axis * STUD_DEPTH_LDU))
        if axis
        else (point - STUD_RADIUS_LDU, point + STUD_RADIUS_LDU)
        for point, axis in dimensions
    )
    return Box((a[0], b[0], c[0]), (a[1], b[1], c[1]))


def lateral_part(part: PhysicalPlacement, palette: dict[str, set[str]]) -> ContactPart:
    """Reject every unreviewed mould, colour, source transform or orientation."""
    pose = part.pose
    if part.ldraw_id != part.part_id or part.color_id not in palette.get(part.part_id, ()):
        raise ValueError("unverified part identity or manufactured colour")
    contacts: tuple[Connector, ...]
    if part.part_id in SUPPORTED_ADAPTERS:
        spec = ADAPTERS[part.part_id]
        if (
            pose.rotation not in UPRIGHT.values()
            or any(v % step for v, step in zip(pose.translation, BUCKET, strict=True))
            or part.source_origin != spec.source_origin
        ):
            raise ValueError("unreviewed upright adapter pose")
        boxes = spec.bodies
        contacts = (
            Connector(BRICK_TOP, UP, True),
            Connector(BRICK_BOTTOM, DOWN, False),
            Connector(spec.lateral_studs[0], SIDE, True),
        )
    elif part.part_id == "3005":
        if pose.rotation not in {compose(turn, SIDEWAYS) for turn in UPRIGHT.values()} or (
            part.source_origin != BRICK_TOP
        ):
            raise ValueError("unreviewed sideways exterior pose")
        boxes = (CAP_BODIES["3005"],)
        contacts = (Connector(BRICK_TOP, UP, True), Connector(BRICK_BOTTOM, DOWN, False))
    else:
        raise ValueError("unreviewed receiver geometry")
    if part.source_basis != LDRAW_X_TO_LOCAL:
        raise ValueError("unreviewed source basis")
    return ContactPart(
        part.part_id,
        tuple(box.transformed(pose) for box in boxes),
        tuple(contact.transformed(pose) for contact in contacts),
    )


def strict_cells(bodies: Iterable[Box], allowed: np.ndarray) -> set[Vector]:
    cells = {cell for body in bodies for cell in body.buckets()}
    if any(
        not all(0 <= v < n for v, n in zip(cell, allowed.shape, strict=True)) or not allowed[cell]
        for cell in cells
    ):
        raise ValueError("positive-volume body exceeds strict material permission")
    return cells


def verify_pair(
    adapter: ContactPart,
    exterior: ContactPart,
    retained: dict[int, ContactPart],
) -> tuple[int, dict[str, object]]:
    """Require one ascending retained anchor and a single outward leaf attachment."""
    if adapter.part_id not in SUPPORTED_ADAPTERS or exterior.part_id != "3005":
        raise ValueError("unsupported lateral configuration")
    if len(retained) > MAX_RETAINED_NEIGHBORS:
        raise ValueError("retained neighbour query limit reached")
    parts = {-1: adapter, -2: exterior, **retained}
    if any(a.overlaps(b) for a, b in product(adapter.bodies, exterior.bodies)):
        raise ValueError("positive-volume adapter/exterior body collision")
    if any(
        a.overlaps(b)
        for added in (adapter, exterior)
        for existing in retained.values()
        for a, b in product(added.bodies, existing.bodies)
    ):
        raise ValueError("positive-volume retained body or envelope collision")
    side = next(stud for stud in adapter.connectors if stud.male and stud.direction != UP)
    exterior_receiver = next(c for c in exterior.connectors if not c.male)
    if not side.mates(exterior_receiver):
        raise ValueError("lateral receiver does not exactly oppose the side stud")
    bottom = next(c for c in adapter.connectors if not c.male)
    anchors = [
        (i, c)
        for i, stock in retained.items()
        if stock.upright_rectangular
        for c in stock.connectors
        if c.mates(bottom)
    ]
    if len(anchors) != 1:
        raise ValueError("no unique reviewed upright anchor")
    owner, anchor = anchors[0]
    reviewed = {(-1, -2, side), (owner, -1, anchor)}
    studs = [(i, c, stud_sweep(c)) for i, part in parts.items() for c in part.connectors if c.male]
    for i, stud, sweep in studs:
        for j, other in parts.items():
            if i == j or (i >= 0 and j >= 0):
                continue
            if any(sweep.overlaps(box) for box in other.bodies) and (i, j, stud) not in reviewed:
                raise ValueError("unreviewed stud/body clearance")
    for (i, _, first), (j, _, second) in combinations(studs, 2):
        if i != j and min(i, j) < 0 and first.overlaps(second):
            raise ValueError("interfering stud clearance envelopes")
    return owner, {
        "uprightEngagement": {"retainedOwner": owner, "pointLdu": anchor.position},
        "lateralEngagement": {"pointLdu": side.position, "studDirection": side.direction},
        "lateralLeafOnly": True,
        "retainedNeighbours": len(retained),
    }


def validate_addition(
    parts: tuple[PhysicalPlacement, PhysicalPlacement],
    index: AssemblyIndex,
    allowed: np.ndarray,
    palette: dict[str, set[str]],
    *,
    subject_cap: int,
    independent_scan: bool = False,
) -> tuple[set[Vector], dict[str, object]]:
    """Validate a leaf pair against a separately validated, unchanged upright assembly."""
    if len(index.placements) + len(parts) > subject_cap:
        raise ValueError("part cap exceeded")
    adapter, exterior = (lateral_part(p, palette) for p in parts)
    bodies = (*adapter.bodies, *exterior.bodies)
    if any(b.low[2] <= 0 for b in bodies):
        raise ValueError("addition would occupy the immutable ground interface")
    cells = strict_cells(bodies, allowed)
    # Extend the candidate window around bodies and protruding studs to find
    # retained tops whose studs enter the window from a neighbouring bucket.
    windows = (
        *bodies,
        *(stud_sweep(c) for p in (adapter, exterior) for c in p.connectors if c.male),
    )
    lo = tuple(min(b.low[a] for b in windows) - STUD_DEPTH_LDU for a in range(3))
    hi = tuple(max(b.high[a] for b in windows) + STUD_DEPTH_LDU for a in range(3))
    window = Box((lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2]))
    if independent_scan:
        neighbors = {i for i, p in index.placements.items() if window.overlaps(legacy_box(p))}
    else:
        nearby_cells = (
            c
            for c in window.buckets()
            if all(0 <= v < n for v, n in zip(c, allowed.shape, strict=True))
        )
        neighbors = {int(index.owners[c]) for c in nearby_cells} - {-1}
    retained = {
        i: ContactPart(
            p.brick_type.part_id,
            (legacy_box(p),),
            legacy_connectors(p),
            p.brick_type.shape == "rectangular",
        )
        for i in sorted(neighbors)
        if window.overlaps(legacy_box(p := index.placements[i]))
    }
    owner, attachment = verify_pair(adapter, exterior, retained)
    visited = {owner}
    pending = [owner]
    while pending:
        current = pending.pop()
        height = index.placements[current].position.z
        if height == 0:
            return cells, attachment
        parents = {
            lower
            for lower in index.links[current] - visited
            if index.placements[lower].position.z < height
        }
        visited.update(parents)
        pending.extend(sorted(parents))
    raise ValueError("upright anchor has no ascending path from immutable ground")
