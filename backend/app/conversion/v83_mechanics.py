"""Bounded mixed-body mechanics for the offline V8.3 refinement pass."""

from collections import Counter, deque
from dataclasses import dataclass
from functools import cache

import numpy as np

from app.conversion import core
from app.conversion.buildability import directly_supports
from app.conversion.geometry_first_v8 import ResourceExhausted
from app.conversion.packing_v8 import MechanicalResult, structural_parts
from app.conversion.part_catalogue import LegoPart
from app.conversion.part_geometry import load_part_geometry
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v84_parts import (
    EXTRA_PART_IDS,
    eligible_extra_parts,
    extra_body_triangles,
    extra_cells,
    v84_supports,
)

SLOPE_ID = "4286"
MAX_NEIGHBORS = 128
LEGAL_ROTATIONS = (0, 90, 180, 270)
# Outer moulding from 4286.dat. Studs are connector interfaces. The closed
# body fills hollow recesses for collision purposes.
SLOPE_PROFILE = ((0.0, 0.0), (3.0, 0.0), (3.0, 3.0), (2.0, 3.0), (0.0, 0.5))


def envelope(placement: core.BrickPlacement) -> tuple[slice, slice, slice]:
    part, pos = placement.brick_type, placement.position
    dx, dy = part.length_studs, part.width_studs
    if placement.orientation_degrees % 180:
        dx, dy = dy, dx
    return (
        slice(pos.x, pos.x + dx),
        slice(pos.y, pos.y + dy),
        slice(pos.z, pos.z + part.height_plates),
    )


@cache
def body_triangles(part_id: str) -> np.ndarray:
    """Closed nominal box or reviewed outer slope hull, in stud/plate coordinates."""
    from app.conversion.v8_outputs import QUAD_TRIANGLES, QUADS

    if part_id in EXTRA_PART_IDS:
        return extra_body_triangles(part_id)
    part = next(part for part in core.BRICK_CATALOGUE if part.part_id == part_id)
    if part_id != SLOPE_ID:
        return (
            np.asarray(QUADS)[:, QUAD_TRIANGLES, :]
            * (part.length_studs, part.width_studs, part.height_plates)
        ).reshape(-1, 3, 3)
    near = [(x, 0, z) for x, z in SLOPE_PROFILE]
    far = [(x, 1, z) for x, z in SLOPE_PROFILE]
    triangles: list[tuple[tuple[float, float, float], ...]] = []
    for i in range(1, len(near) - 1):
        triangles.extend(((near[0], near[i], near[i + 1]), (far[0], far[i + 1], far[i])))
    for i in range(len(near)):
        j = (i + 1) % len(near)
        triangles.extend(((near[i], far[i], near[j]), (near[j], far[i], far[j])))
    return np.asarray(triangles)


def body_overlap(first: core.BrickPlacement, second: core.BrickPlacement) -> bool:
    """Test positive-volume hull overlap on the admitted axis-aligned integer grid.

    Rectangular bodies fill any intersecting cell. The slope hull has positive
    volume in exactly the coarse cells shown below. Two slopes in overlapping
    envelopes are conservatively rejected (complementary slope nesting is outside
    this milestone).
    """
    a, b = envelope(first), envelope(second)
    low = tuple(max(x.start, y.start) for x, y in zip(a, b, strict=True))
    high = tuple(min(x.stop, y.stop) for x, y in zip(a, b, strict=True))
    if any(x >= y for x, y in zip(low, high, strict=True)):
        return False
    if first.brick_type.part_id in EXTRA_PART_IDS or second.brick_type.part_id in EXTRA_PART_IDS:
        # Each mask contains every grid cell of positive body volume. A shared
        # cell is conservatively treated as an intersection.
        intersection = []
        for placement, section in ((first, a), (second, b)):
            selection = tuple(
                slice(lo - s.start, hi - s.start)
                for lo, hi, s in zip(low, high, section, strict=True)
            )
            intersection.append(body_cells(placement, positive_volume=True)[selection])
        return bool(np.any(intersection[0] & intersection[1]))
    if first.brick_type.part_id != SLOPE_ID:
        first, second = second, first
    if first.brick_type.part_id != SLOPE_ID or second.brick_type.part_id == SLOPE_ID:
        return True
    sloped = envelope(first)
    for x in range(low[0], high[0]):
        for y in range(low[1], high[1]):
            column = {
                0: x - sloped[0].start,
                90: sloped[1].stop - y - 1,
                180: sloped[0].stop - x - 1,
                270: y - sloped[1].start,
            }[first.orientation_degrees]
            # At the high edge of the first stud, roof = 1.75 plates.
            if low[2] - sloped[2].start < (2 if column == 0 else 3):
                return True
    return False


@cache
def slope_cells(rotation: int, *, positive_volume: bool) -> np.ndarray:
    """Report coarse target cells touched by the reviewed hull or containing its center."""
    # Maximum roof height per stud, or roof height sampled at the stud center.
    roof = (1.75, 3.0, 3.0) if positive_volume else (1.125, 2.375, 3.0)
    z = np.arange(3, dtype=float) + (0 if positive_volume else 0.5)
    cells = np.asarray(roof)[:, None, None] > z
    return np.rot90(cells, k=-(rotation // 90), axes=(0, 1))


def inside_protection(placement: core.BrickPlacement, allowed: np.ndarray) -> bool:
    section = envelope(placement)
    if any(s.start < 0 or s.stop > n for s, n in zip(section, allowed.shape, strict=True)):
        return False
    patch = allowed[section]
    if placement.brick_type.shape != "rectangular":
        patch = patch[body_cells(placement, positive_volume=True)]
    return bool(patch.all())


def body_cells(placement: core.BrickPlacement, *, positive_volume: bool) -> np.ndarray:
    key = placement.brick_type.part_id
    if key == SLOPE_ID:
        return slope_cells(placement.orientation_degrees, positive_volume=positive_volume)
    if key in EXTRA_PART_IDS:
        return extra_cells(key, placement.orientation_degrees, positive_volume=positive_volume)
    if placement.brick_type.shape != "rectangular":
        raise ValueError(f"No reviewed body for part {key}.")
    return np.ones(tuple(s.stop - s.start for s in envelope(placement)), dtype=bool)


def neighbors(owners: np.ndarray, section: tuple[slice, slice, slice]) -> set[int]:
    # Vertical interfaces at the bottom/top planes and potential body neighbors.
    padded = tuple(
        slice(max(0, axis.start - 1), min(size, axis.stop + 1))
        for axis, size in zip(section, owners.shape, strict=True)
    )
    return set(np.unique(owners[padded]).tolist()) - {-1}


@cache
def eligible_parts(*, expanded: bool = False) -> dict[str, LegoPart]:
    return {
        part.part_id: part
        for part in (
            *structural_parts(),
            *(
                p
                for p in core.BRICK_CATALOGUE
                if p.part_id == SLOPE_ID and load_part_geometry(SLOPE_ID) is not None
            ),
            *(eligible_extra_parts().values() if expanded else ()),
        )
    }


@dataclass(slots=True)
class AssemblyIndex:
    owners: np.ndarray
    placements: dict[int, core.BrickPlacement]
    links: dict[int, set[int]]
    lineage: dict[int, frozenset[int]]
    allowed: np.ndarray
    next_id: int
    expanded: bool = False

    @classmethod
    def build(
        cls,
        placements: tuple[core.BrickPlacement, ...],
        allowed: np.ndarray,
        *,
        expanded: bool = False,
    ) -> "AssemblyIndex":
        index = cls(np.full(allowed.shape, -1, dtype=np.int32), {}, {}, {}, allowed, 0, expanded)
        catalogue = eligible_parts(expanded=expanded)
        for origin, placement in enumerate(placements):
            part = placement.brick_type
            section = envelope(placement)
            if (
                part != catalogue.get(part.part_id)
                or placement.orientation_degrees not in LEGAL_ROTATIONS
                or (expanded and not _verified_colour(placement))
                or any(
                    s.start < 0 or s.stop > n for s, n in zip(section, allowed.shape, strict=True)
                )
            ):
                raise ValueError("Unevaluated or out-of-grid placement in refinement assembly.")
            # The spatial index reserves the full envelope. Even a narrow-phase
            # clearance is insufficient to permit overlapping envelope owners.
            local = index.owners[section]
            if np.any(local >= 0):
                overlapping = set(np.unique(local).tolist()) - {-1}
                if any(body_overlap(placement, index.placements[i]) for i in overlapping):
                    raise ValueError("Collision between mixed part bodies.")
                raise ValueError("Overlapping reserved envelopes.")
            if not inside_protection(placement, allowed):
                raise ValueError("Overlapping envelopes or protected-space intrusion.")
            fringe = neighbors(index.owners, section)
            if len(fringe) > MAX_NEIGHBORS:
                raise ResourceExhausted("Mixed geometry neighborhood limit exceeded.")
            index.insert(placement, frozenset((origin,)), fringe)
        return index

    def supports(self, lower: core.BrickPlacement, upper: core.BrickPlacement) -> bool:
        return (v84_supports if self.expanded else directly_supports)(lower, upper)

    def insert(
        self, placement: core.BrickPlacement, lineage: frozenset[int], fringe: set[int]
    ) -> None:
        idx = self.next_id
        self.next_id += 1
        self.owners[envelope(placement)] = idx
        self.placements[idx] = placement
        self.lineage[idx] = lineage
        links = {
            other
            for other in fringe
            if self.supports(self.placements[other], placement)
            or self.supports(placement, self.placements[other])
        }
        self.links[idx] = links
        for other in links:
            self.links[other].add(idx)

    def replace(
        self,
        removed: set[int],
        added: tuple[core.BrickPlacement, ...],
        cap: int,
        *,
        commit: bool = True,
    ) -> str | None:
        if not added or (not removed and not self.expanded):
            return "empty replacement"
        if len(self.placements) - len(removed) + len(added) > cap:
            return "part cap"
        if len(removed) > MAX_NEIGHBORS or len(added) > MAX_NEIGHBORS:
            return "neighborhood limit"
        original_links = set().union(*(self.links[idx] for idx in removed)) - removed
        if len(original_links) > MAX_NEIGHBORS:
            return "neighborhood limit"
        original_z = min((self.placements[idx].position.z for idx in removed), default=0)
        fringe = set(original_links)
        catalogue = eligible_parts(expanded=self.expanded)
        for i, placement in enumerate(added):
            if (
                placement.brick_type != catalogue.get(placement.brick_type.part_id)
                or placement.orientation_degrees not in LEGAL_ROTATIONS
            ):
                return "ineligible part configuration"
            if self.expanded and not _verified_colour(placement):
                return "unverified part colour"
            section = envelope(placement)
            if self.expanded and any(
                s.start < 0 or s.stop > n for s, n in zip(section, self.allowed.shape, strict=True)
            ):
                return "out of bounds"
            if not inside_protection(placement, self.allowed):
                return "protected space"
            overlapping = set(np.unique(self.owners[section]).tolist()) - {-1} - removed
            if any(body_overlap(placement, self.placements[other]) for other in overlapping):
                return "body collision"
            if overlapping:
                return "reserved body envelope"
            for previous in added[:i]:
                if all(
                    a.start < b.stop and b.start < a.stop
                    for a, b in zip(section, envelope(previous), strict=True)
                ):
                    return "overlapping replacement envelopes"
            fringe.update(neighbors(self.owners, section) - removed)
            if len(fringe) > MAX_NEIGHBORS:
                return "neighborhood limit"

        candidate_ids = range(self.next_id, self.next_id + len(added))
        local = {idx: self.placements[idx] for idx in fringe}
        local.update(zip(candidate_ids, added, strict=True))
        # Track only direct replacements of lost support. Existing unaffected
        # incoming links remain intact regardless of connections outside the fringe.
        connections: dict[int, set[int]] = {idx: set() for idx in candidate_ids}
        for idx in candidate_ids:
            for other, neighbor in local.items():
                if self.supports(neighbor, local[idx]) or self.supports(local[idx], neighbor):
                    connections[idx].add(other)
        for idx in (*candidate_ids, *sorted(original_links)):
            placement = local[idx]
            if not self.expanded and idx in candidate_ids and placement.position.z < original_z:
                return "lowered support origin"
            if placement.position.z == 0:
                continue
            unchanged_support = idx in fringe and any(
                self.placements[lower].position.z < placement.position.z
                for lower in self.links[idx] - removed
            )
            inserted_support = any(
                local[lower].position.z < placement.position.z
                for lower in (
                    connections[idx]
                    if idx in candidate_ids
                    else (i for i in candidate_ids if idx in connections[i])
                )
            )
            if not unchanged_support and not inserted_support:
                return "lost direct support"

        if self.expanded:
            for other in original_links:
                external_z = local[other].position.z
                original_directions = {
                    self.placements[i].position.z < external_z for i in self.links[other] & removed
                }
                new_directions = {
                    local[i].position.z < external_z
                    for i in candidate_ids
                    if other in connections[i]
                }
                if not original_directions <= new_directions:
                    return "lost external attachment"

        # Preserve all external attachment paths. For multi-part substitutions
        # this intentionally requires a single pre-existing region in the patch.
        before_ids = removed | fringe
        before = {idx: self.links[idx] & before_ids for idx in before_ids}
        if removed and not any(removed <= group for group in components(before)):
            return "replacement crosses original connector groups"
        after = {idx: self.links[idx] & fringe for idx in fringe}
        for idx, linked in connections.items():
            after[idx] = linked.copy()
            for other in linked:
                after.setdefault(other, set()).add(idx)
        required = set(candidate_ids) | original_links
        if not any(required <= group for group in components(after)):
            return "fragmented connector paths"
        if (
            not original_links
            and not any(links & fringe for links in connections.values())
            and not any(p.position.z == 0 for p in added)
        ):
            return "lost grounding"

        if not commit:
            return None
        # New placements descend through preserved support paths. The independent
        # final graph also checks lineage, catching any missed component split.
        origins = frozenset().union(*(self.lineage[idx] for idx in removed))
        for idx in removed:
            self.owners[envelope(self.placements.pop(idx))] = -1
            self.lineage.pop(idx)
            for other in self.links.pop(idx):
                self.links[other].discard(idx)
        for placement in added:
            self.insert(placement, origins, neighbors(self.owners, envelope(placement)))
        return None


def _verified_colour(placement: core.BrickPlacement) -> bool:
    color = REFINEMENT_COLORS_BY_KEY.get(placement.color)
    return (
        color is not None
        and placement.color_id in (None, color.color_id)
        and verified(placement.brick_type, color)
    )


def components(links: dict[int, set[int]]) -> list[set[int]]:
    remaining = set(links)
    groups = []
    for first in links:
        if first not in remaining:
            continue
        queue = deque((first,))
        remaining.remove(first)
        group = {first}
        while queue:
            connected = remaining & links[queue.popleft()]
            remaining.difference_update(connected)
            group.update(connected)
            queue.extend(connected)
        groups.append(group)
    return groups


def validate_final(
    index: AssemblyIndex, original_groups: list[set[int]], cap: int
) -> tuple[MechanicalResult, dict[str, object]]:
    ids = list(index.placements)
    placements = tuple(index.placements.values())
    rebuilt = AssemblyIndex.build(placements, index.allowed, expanded=index.expanded)
    old_groups = {origin: label for label, group in enumerate(original_groups) for origin in group}
    partitions: Counter[int] = Counter()
    groups = components(rebuilt.links)
    for group in groups:
        labels = {old_groups[origin] for idx in group for origin in index.lineage[ids[idx]]}
        partitions.update(labels)
    if set(partitions) != set(old_groups.values()) or max(partitions.values(), default=0) > 1:
        raise ValueError("Refinement fragmented an original connector component.")
    if any(
        not rebuilt.links[j]
        and any(len(original_groups[old_groups[o]]) > 1 for o in index.lineage[idx])
        for j, idx in enumerate(ids)
    ):
        raise ValueError("Refinement created a new isolated placement.")

    unsupported = 0
    grounded: set[int] = set()
    for idx in sorted(rebuilt.placements, key=lambda i: rebuilt.placements[i].position.z):
        z = rebuilt.placements[idx].position.z
        lower = {other for other in rebuilt.links[idx] if rebuilt.placements[other].position.z < z}
        if z == 0 or lower & grounded:
            grounded.add(idx)
        unsupported += int(z > 0 and not lower)
    if unsupported or len(grounded) != len(placements):
        raise ValueError("Final mixed assembly has unsupported or ungrounded placements.")
    # Coarse diagnostics count cells whose centers are inside the body. The
    # historical metric consumes these cells. The new evaluator uses the hull.
    occupancy = rebuilt.owners >= 0
    for placement in placements:
        if placement.brick_type.shape == "rectangular":
            continue
        occupancy[envelope(placement)] = body_cells(placement, positive_volume=False)
    mechanical = MechanicalResult(
        occupancy,
        0,
        0,
        0,
        0,
        len(placements) > cap,
        unsupported,
        len(placements) - len(grounded),
        sum(map(len, rebuilt.links.values())) // 2,
        sum(not links for links in rebuilt.links.values()),
        len(groups),
        max(map(len, groups), default=0) / len(placements) if placements else 0.0,
    )
    return mechanical, {
        "originalPartitionPreserved": True,
        "originalComponents": len(original_groups),
        "componentSizes": sorted(map(len, groups), reverse=True),
        "bodyPolicy": "disjoint reserved envelopes with reviewed mixed-body hulls"
        if index.expanded
        else "disjoint reserved envelopes with reviewed 4286 body hull",
        "stability": "not evaluated",
        "humanAssemblyFeasibility": "not evaluated",
    }
