"""Bounded stock replacement and local mixed physical interference checks."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache

import numpy as np

from app.conversion.geometry_first_v8 import ResourceExhausted
from app.conversion.v83_mechanics import AssemblyIndex, envelope, inside_protection
from app.conversion.v84_parts import EXTRA_PART_IDS, _profile, _world_interfaces
from app.conversion.v84_reconstruction import Cell, repack
from app.conversion.v87_refinement import (
    CARDINAL_STEPS,
    Placement,
    _in_grid,
    _inherit_colours,
    _placement,
    specialized_options,
)
from app.conversion.v88_fixture import Box, Connector, _stud_box, aligned_cap, connectors, placement
from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD, UPRIGHT, grid_to_ldu
from app.conversion.v88_regional import Option, _offset_body

MAX_REPLACED = 4
MAX_JOINT_OPTIONS = 96
MAX_PRIMARY_HULLS = 4
MAX_STOCK_PROBES = 192
MAX_MIXED_QUERIES = 512
# Trial only on the two section-reviewed interfaces from the jumper fixture.
OFFSET_PAIRS = {("3023", "15573"), ("15573", "3024")}


def stock_owners(index: AssemblyIndex, part: Placement) -> set[int]:
    return set(np.unique(index.owners[envelope(part)]).tolist()) - {-1}


def joint_options(
    index: AssemblyIndex,
    cell: Cell,
    missing: bool,
    points: np.ndarray,
    normals: np.ndarray,
    offsets: tuple[Option, ...] = (),
) -> Iterator[Option]:
    """Search exterior and bridge stock together, then retile both cut footprints."""
    x, y, z = cell
    hulls = specialized_options(cell, missing, points, normals)[:MAX_PRIMARY_HULLS]
    primaries = [
        _placement(
            part.brick_type.part_id,
            (part.position.x, part.position.y, part.position.z + dz),
            part.orientation_degrees,
        )
        for _, part in hulls
        for dz in (0, -1, 1)
    ]
    primaries = [_placement("3024", cell), *primaries]
    proposals: list[tuple[tuple[Placement, ...], tuple[Option, ...]]] = []
    for primary in primaries:
        proposals.append(((primary,), ()))
    for option in offsets:
        jumper = option.offset[0]
        box = _offset_body(jumper)
        (a, b, c), _ = box
        x0, y0, z0 = a // LDU_PER_STUD, b // LDU_PER_STUD, c // LDU_PER_PLATE
        angle = 90 if jumper.pose.rotation == UPRIGHT[90] else 0
        # Retile conflicting neighbor stock around a section-reviewed 3023
        # anchor. If a 3023 already sits at jumper height it may be removed.
        support = _placement("3023", (x0, y0, z0 - 1), angle)
        placeholder = _placement("3023", (x0, y0, z0), angle)
        proposals.append(((support, placeholder), (option,)))

    probes = 0
    yielded = 0
    for proposed, offset in proposals:
        primary = proposed[0]
        if not _in_grid(primary, index.allowed.shape) or primary.position.z <= 0:
            continue
        sx, sy, sz = envelope(primary)
        plans = [proposed]
        if not offset and sz.start > 1:
            for i in range(sx.start, sx.stop):
                for j in range(sy.start, sy.stop):
                    for dx, dy in CARDINAL_STEPS:
                        bridge = _placement(
                            "3023",
                            (min(i, i + dx), min(j, j + dy), sz.start - 1),
                            90 if dy else 0,
                        )
                        if index.supports(bridge, primary):
                            plans.append((primary, bridge))
        for plan in plans:
            probes += 1
            if probes > MAX_STOCK_PROBES or yielded >= MAX_JOINT_OPTIONS:
                return
            if any(not _in_grid(p, index.allowed.shape) or p.position.z <= 0 for p in plan):
                continue
            if any(
                not inside_protection(p, index.allowed) for p in plan if not offset or p != plan[-1]
            ):
                continue
            removed = set().union(*(stock_owners(index, part) for part in plan))
            if len(removed) > MAX_REPLACED or any(
                index.placements[i].position.z == 0
                or index.placements[i].brick_type.shape != "rectangular"
                for i in removed
            ):
                continue
            for plates_first in (False, True) if removed else (False,):
                stock = repack(index, plan, removed, plates_first=plates_first)
                if stock is None:
                    continue
                if offset:
                    stock = tuple(p for p in stock if p != plan[-1])
                method = "joint half-stud" if offset else "joint upright"
                yield Option(
                    method,
                    frozenset(removed),
                    _inherit_colours(index, removed, stock),
                    offset[0].offset if offset else (),
                )
                yielded += 1
                if yielded >= MAX_JOINT_OPTIONS:
                    return


@cache
def legacy_box(part: Placement) -> Box:
    section = envelope(part)
    return Box(
        grid_to_ldu((section[0].start, section[1].start, section[2].start)),
        grid_to_ldu((section[0].stop, section[1].stop, section[2].stop)),
    )


def _specialized_intersection(part: Placement, box: Box) -> bool | None:
    """Positive-volume intersection with the V8.4 extruded reviewed hull."""
    key = part.brick_type.part_id
    if key not in EXTRA_PART_IDS:
        return None
    outer = legacy_box(part)
    rotation = UPRIGHT[part.orientation_degrees]
    # Rotation is a signed permutation. Read the relevant matrix column.
    local_axis = 1 if key == "15068" else 0
    world_axis = next(i for i in range(2) if rotation[i][local_axis])
    if rotation[world_axis][local_axis] > 0:
        left = (box.low[world_axis] - outer.low[world_axis]) / LDU_PER_STUD
        right = (box.high[world_axis] - outer.low[world_axis]) / LDU_PER_STUD
    else:
        left = (outer.high[world_axis] - box.high[world_axis]) / LDU_PER_STUD
        right = (outer.high[world_axis] - box.low[world_axis]) / LDU_PER_STUD
    low = (box.low[2] - outer.low[2]) / LDU_PER_PLATE
    high = (box.high[2] - outer.low[2]) / LDU_PER_PLATE
    ends, roof, floor = _profile(key)
    for i, bottom in enumerate(floor):
        a, b = max(left, ends[i]), min(right, ends[i + 1])
        if a < b and high > bottom:
            height = np.interp((a, b), ends[i : i + 2], roof[i : i + 2]).max()
            if height > max(low, bottom):
                return True
    return False


@cache
def legacy_connectors(part: Placement) -> tuple[Connector, ...]:
    studs, receivers = _world_interfaces(part)
    return (
        *(Connector(grid_to_ldu(c.coordinate), (0, 0, 1), True) for c in studs),
        *(Connector(grid_to_ldu(c.coordinate), (0, 0, -1), False) for c in receivers),
    )


@dataclass(frozen=True, slots=True)
class MixedEvidence:
    body_collisions: tuple[tuple[int, int], ...]
    reserved_conflicts: tuple[tuple[int, int], ...]
    uncertain_clearance: tuple[tuple[int, int, Cell], ...]
    engagements: tuple[tuple[int, int, Cell], ...]
    unsupported_receivers: tuple[Cell, ...]
    lost_external_engagements: tuple[tuple[int, Cell], ...]
    queries: int

    @property
    def passed(self) -> bool:
        return not (
            self.body_collisions
            or self.reserved_conflicts
            or self.uncertain_clearance
            or self.unsupported_receivers
            or self.lost_external_engagements
        )


def mixed_evidence(
    index: AssemblyIndex, option: Option, *, max_queries: int = MAX_MIXED_QUERIES
) -> MixedEvidence:
    """Read-only bucket queries. Keep specialized reservations even with clear hulls."""
    if len(option.offset) != 2:
        raise ValueError("Mixed check requires the reviewed jumper and cap pair.")
    if tuple(p.part_id for p in option.offset) != ("15573", "3024"):
        raise ValueError("Unreviewed mixed placement families.")
    jumper, cap = option.offset
    if (
        cap != aligned_cap(jumper)
        or jumper != placement("15573", jumper.pose)
        or jumper.pose.rotation not in UPRIGHT.values()
        or jumper.pose.translation[2] % LDU_PER_PLATE
        or any(value % LDU_PER_STUD for value in jumper.pose.translation[:2])
    ):
        raise ValueError("Unreviewed physical pose or colour.")
    bodies = tuple(map(_offset_body, option.offset))
    physical = tuple(connectors(p.part_id, p.pose) for p in option.offset)
    offset_ids = (-1, -2)
    added_ids = tuple(range(index.next_id, index.next_id + len(option.upright)))
    additions = dict(zip(added_ids, option.upright, strict=True))

    def nearby(box: Box) -> dict[int, Placement]:
        owners = (
            {
                int(index.owners[c])
                for c in box.buckets()
                if all(0 <= v < n for v, n in zip(c, index.allowed.shape, strict=True))
            }
            - {-1}
            - option.removed
        )
        return {**{i: index.placements[i] for i in sorted(owners)}, **additions}

    queries = 0

    def probe() -> None:
        nonlocal queries
        queries += 1
        if queries > max_queries:
            raise ResourceExhausted("Mixed mechanical query limit.")

    collisions, reserved, clearance, engagements = set(), set(), set(), set()
    unsupported = set()
    for i, body, interfaces in zip(offset_ids, bodies, physical, strict=True):
        family = option.offset[-i - 1].part_id
        # Include one plate below to find studs whose envelopes enter the body.
        a, b, c = body.low
        candidates = nearby(Box((a, b, c - LDU_PER_PLATE), body.high))
        for owner, legacy in candidates.items():
            probe()
            hull = legacy_box(legacy)
            if body.overlaps(hull):
                if legacy.brick_type.shape == "rectangular" or _specialized_intersection(
                    legacy, body
                ):
                    collisions.add((i, owner))
                else:
                    reserved.add((i, owner))
            for stud in legacy_connectors(legacy):
                if not stud.male or not _stud_box(stud).overlaps(body):
                    continue
                if (legacy.brick_type.part_id, family) in OFFSET_PAIRS and any(
                    stud.mates(receiver) for receiver in interfaces
                ):
                    engagements.add((owner, i, stud.position))
                else:
                    clearance.add((owner, i, stud.position))
        for stud in interfaces:
            if not stud.male:
                continue
            sweep = _stud_box(stud)
            for owner, legacy in nearby(sweep).items():
                probe()
                if sweep.overlaps(legacy_box(legacy)):
                    clearance.add((i, owner, stud.position))
    jumper_stud = physical[0][0]
    if jumper_stud.mates(physical[1][1]):
        engagements.add((-1, -2, jumper_stud.position))
    for i, interfaces in zip(offset_ids, physical, strict=True):
        for receiver in interfaces:
            if not receiver.male and not any(
                upper == i and point == receiver.position for _, upper, point in engagements
            ):
                unsupported.add(receiver.position)
    lost = set()
    for removed in sorted(option.removed):
        for owner in sorted(index.links[removed] - option.removed):
            for contact in legacy_connectors(index.placements[owner]):
                if not any(
                    contact.mates(old) for old in legacy_connectors(index.placements[removed])
                ):
                    continue
                if any(
                    contact.mates(new)
                    for part in additions.values()
                    for new in legacy_connectors(part)
                ) or any(
                    owner in (a, b) and point == contact.position for a, b, point in engagements
                ):
                    continue
                lost.add((owner, contact.position))
    return MixedEvidence(
        tuple(sorted(collisions)),
        tuple(sorted(reserved)),
        tuple(sorted(clearance)),
        tuple(sorted(engagements)),
        tuple(sorted(unsupported)),
        tuple(sorted(lost)),
        queries,
    )
