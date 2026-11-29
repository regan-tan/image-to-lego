"""Coverage-first stock transactions for the offline V8.13 checkpoint experiment."""

from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from heapq import heappop, heappush
from itertools import product
from math import prod

import numpy as np

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import LegoPart
from app.conversion.v83_mechanics import AssemblyIndex, body_cells, envelope
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v83_surface import apply_colour
from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD
from app.conversion.v89_local import legacy_connectors

Cell = tuple[int, int, int]
Section = tuple[slice, slice, slice]


@dataclass(frozen=True, slots=True)
class Stock:
    part: LegoPart
    angle: int
    size: Cell

    def section(self, cell: Cell) -> Section:
        x, y, z = cell
        dx, dy, dz = self.size
        return slice(x, x + dx), slice(y, y + dy), slice(z, z + dz)

    def place(self, cell: Cell, colour: str) -> BrickPlacement:
        return apply_colour(
            BrickPlacement(self.part, GridPosition(*cell), self.angle),
            REFINEMENT_COLORS_BY_KEY[colour],
        )


@cache
def stock_shapes() -> tuple[Stock, ...]:
    shapes = []
    for part in structural_parts():
        dx, dy, dz = part.length_studs, part.width_studs, part.height_plates
        shapes.append(Stock(part, 0, (dx, dy, dz)))
        if dx != dy:
            shapes.append(Stock(part, 90, (dy, dx, dz)))
    return tuple(sorted(shapes, key=lambda s: (-prod(s.size), s.part.part_id, s.angle)))


def rectangles(mask: np.ndarray, size: Cell) -> Iterator[Cell]:
    """Find solid rectangular runs using one Boolean grid per stock size."""
    nx, ny, nz = (n - d + 1 for n, d in zip(mask.shape, size, strict=True))
    if min(nx, ny, nz) <= 0:
        return
    matches = mask[:nx, :ny, :nz].copy()
    for x, y, z in product(*(range(d) for d in size)):
        if x or y or z:
            matches &= mask[x : x + nx, y : y + ny, z : z + nz]
    for x, y, z in np.argwhere(matches).tolist():
        yield x, y, z


def center_occupancy(index: AssemblyIndex) -> np.ndarray:
    occupied = index.owners >= 0
    for part in index.placements.values():
        if part.brick_type.shape != "rectangular":
            occupied[envelope(part)] = body_cells(part, positive_volume=False)
    return occupied


def missing_classes(
    shell: np.ndarray,
    reinforcement: np.ndarray,
    historical_shell: np.ndarray,
    permission: np.ndarray,
    occupied: np.ndarray,
) -> np.ndarray:
    """Partition omissions; historical coverage itself is still measured independently."""
    classes = np.zeros(occupied.shape, dtype=np.uint8)
    classes[permission & ~historical_shell] = 4
    classes[historical_shell] = 3
    classes[reinforcement] = 2
    classes[shell] = 1
    classes[occupied] = 0
    return classes


def placement_record(part: BrickPlacement) -> dict[str, object]:
    return {
        "partId": part.brick_type.part_id,
        "position": [part.position.x, part.position.y, part.position.z],
        "rotation": part.orientation_degrees,
        "colour": part.color,
    }


def preserves_engagements(
    index: AssemblyIndex, removed: set[int], replacement: BrickPlacement
) -> bool:
    """Keep each formerly engaged external coordinate, polarity and neighbor."""
    new = {(conn.position, conn.male) for conn in legacy_connectors(replacement)}
    for owner in removed:
        old = {(conn.position, conn.male) for conn in legacy_connectors(index.placements[owner])}
        for neighbor in index.links[owner] - removed:
            external = {
                (conn.position, not conn.male)
                for conn in legacy_connectors(index.placements[neighbor])
            }
            if (old & external) - new:
                return False
    return True


def consolidate(
    index: AssemblyIndex, cap: int, proposal_limit: int, *, backing: np.ndarray | None = None
) -> dict[str, object]:
    """Replace uniform-colour stock above ground, optionally adding permitted backing."""
    rectangular = index.owners >= 0
    for part in index.placements.values():
        if part.position.z == 0 or part.brick_type.shape != "rectangular":
            rectangular[envelope(part)] = False
    accepted = []
    saved = 0
    backing_savings = 0
    backing_cells = 0
    envelope_permission = rectangular.copy()
    if backing is not None:
        envelope_permission |= backing & index.allowed & (index.owners < 0)
        envelope_permission[:, :, 0] = False
    rejected: Counter[str] = Counter()
    examined = 0
    for stock in stock_shapes():
        if prod(stock.size) == 1:
            continue
        # In any exact tiling, the part covering the minimum corner starts
        # there. Filter anchors before spending proposals on complete patches.
        anchors = sorted(
            (part.position.x, part.position.y, part.position.z)
            for part in index.placements.values()
            if part.position.z > 0
            and part.brick_type.shape == "rectangular"
            and prod(
                (
                    part.brick_type.length_studs,
                    part.brick_type.width_studs,
                    part.brick_type.height_plates,
                )
            )
            < prod(stock.size)
        )
        for cell in anchors:
            if examined == proposal_limit:
                break
            section = stock.section(cell)
            if any(axis.stop > n for axis, n in zip(section, rectangular.shape, strict=True)):
                continue
            if not envelope_permission[section].all():
                continue
            examined += 1
            owners = index.owners[section]
            added_cells = int((owners < 0).sum())
            removed = set(np.unique(owners).tolist()) - {-1}
            if len(removed) < 2:
                rejected["already one part"] += 1
                continue
            originals = tuple(index.placements[idx] for idx in sorted(removed))
            if any(
                any(
                    a.start < b.start or a.stop > b.stop
                    for a, b in zip(envelope(part), section, strict=True)
                )
                for part in originals
            ):
                rejected["cuts existing part"] += 1
                continue
            colour = originals[0].color
            if any(part.color != colour for part in originals):
                rejected["colour boundary"] += 1
                continue
            if not verified(stock.part, REFINEMENT_COLORS_BY_KEY[colour]):
                rejected["unverified part colour"] += 1
                continue
            replacement = stock.place(cell, colour)
            if not preserves_engagements(index, removed, replacement):
                rejected["lost exact engagement"] += 1
                continue
            reason = index.replace(removed, (replacement,), cap)
            if reason:
                rejected[reason] += 1
                continue
            accepted.append(
                {
                    "removed": [placement_record(part) for part in originals],
                    "added": placement_record(replacement),
                    "saved": len(originals) - 1,
                    "additionalBackingCells": added_cells,
                }
            )
            if added_cells:
                backing_savings += len(originals) - 1
                backing_cells += added_cells
            else:
                saved += len(originals) - 1
        if examined == proposal_limit:
            break
    return {
        "examined": examined,
        "proposalLimit": proposal_limit,
        "rejectedByReason": dict(rejected),
        "accepted": accepted,
        "equivalentGeometryAndColourSavings": saved,
        "additiveBackingSavings": backing_savings,
        "addedBackingCells": backing_cells,
        "lostExternalEngagements": 0,
        "removedInternalSeamsAndInterfaces": len(accepted),
    }


def existing_studs(index: AssemblyIndex) -> np.ndarray:
    """Stud positions at placement base planes, expressed in grid cells."""
    studs = np.zeros(index.owners.shape, dtype=bool)
    for part in index.placements.values():
        for conn in legacy_connectors(part):
            if conn.male:
                x, y, z = conn.position
                plane = z // LDU_PER_PLATE
                if 0 < plane < studs.shape[2]:
                    studs[x // LDU_PER_STUD, y // LDU_PER_STUD, plane] = True
    return studs


@dataclass(frozen=True, slots=True)
class Proposal:
    stock: Stock
    cell: Cell
    tier: int
    gain: int
    visible: int
    region: int

    @property
    def priority(self) -> tuple[int, int, int, int, int]:
        return -self.tier, -self.gain, -self.visible, self.cell[2], self.region


def recover(
    index: AssemblyIndex,
    classes: np.ndarray,
    visible: np.ndarray,
    regions: np.ndarray,
    cap: int,
    proposal_limit: int,
    *,
    regional_window: Section | None = None,
    adaptive_only: bool = False,
) -> tuple[dict[str, object], dict[str, np.ndarray]]:
    """Activate all feasible stock sizes on exact studs, then spend one shared budget."""
    free = index.allowed & (index.owners < 0)
    free[:, :, 0] = False  # Freeze all foundation receivers.
    if regional_window is not None:
        regional = free[regional_window].copy()
        free[:] = False
        free[regional_window] = regional
    adaptive = (classes == 1) | (classes == 2)
    initial_studs = existing_studs(index)
    proposals_by_height: dict[int, list[Proposal]] = defaultdict(list)
    geometric = np.zeros_like(free)
    direct = np.zeros_like(free)
    reachable = np.zeros_like(free)
    direct_anchors = np.zeros_like(free)
    reachable_anchors = np.zeros_like(free)
    capacity = np.zeros(free.shape, dtype=np.uint8)
    shape_options = np.zeros(free.shape, dtype=np.uint64)
    examined = 0
    for shape_id, stock in enumerate(stock_shapes()):
        for cell in rectangles(free, stock.size):
            if examined == proposal_limit:
                break
            examined += 1
            section = stock.section(cell)
            material = classes[section]
            adaptive_gain = int(adaptive[section].sum())
            visible_gain = int(((material == 1) & visible[section]).sum())
            x, y, z = cell
            high = section[2].stop
            backing = bool(adaptive[section[0], section[1], high : high + stock.size[2]].any())
            tier = 1
            if adaptive_gain:
                tier = 2
            if visible_gain:
                tier = 3
            if backing or np.any(material == 2):
                tier = 4
            region = int(regions[x, y, z])
            gain = adaptive_gain if adaptive_gain else int(np.count_nonzero(material))
            proposals_by_height[z].append(Proposal(stock, cell, tier, gain, visible_gain, region))
            geometric[section] = True
            capacity[section] = np.maximum(capacity[section], prod(stock.size))
            shape_options[section] |= np.uint64(1 << shape_id)
        if examined == proposal_limit:
            break

    # Strictly increasing support heights make one upward pass sufficient for
    # optimistic reachability. Overlapping proposals are allowed in this bound.
    optimistic = initial_studs.copy()
    available: list[Proposal] = []
    waiting: dict[Cell, list[int]] = defaultdict(list)
    queue: list[tuple[tuple[int, int, int, int, int], int]] = []
    queued: set[int] = set()
    for z, proposals in sorted(proposals_by_height.items()):
        for proposal in proposals:
            sx, sy, sz = section = proposal.stock.section(proposal.cell)
            anchored = bool(initial_studs[sx, sy, z].any())
            if anchored:
                direct[section] = True
                direct_anchors[proposal.cell] = True
            if not optimistic[sx, sy, z].any():
                continue
            reachable[section] = True
            reachable_anchors[proposal.cell] = True
            number = len(available)
            available.append(proposal)
            if sz.stop < initial_studs.shape[2]:
                optimistic[sx, sy, sz.stop] = True
            if anchored:
                heappush(queue, (proposal.priority, number))
                queued.add(number)
            else:
                for x, y in product(range(sx.start, sx.stop), range(sy.start, sy.stop)):
                    waiting[x, y, z].append(number)

    rejected: Counter[str] = Counter()
    accepted = []
    consumed: set[int] = set()
    while queue and len(index.placements) < cap:
        _, number = heappop(queue)
        if number in consumed:
            continue
        proposal = available[number]
        sx, sy, sz = section = proposal.stock.section(proposal.cell)
        if (index.owners[section] >= 0).any():
            rejected["overlap with accepted stock"] += 1
            continue
        part = proposal.stock.place(proposal.cell, DEFAULT_COLOR)
        dependent = None
        if proposal.tier == 4 and len(index.placements) + 2 <= cap:
            upper_ids = {
                next_number
                for x, y in product(range(sx.start, sx.stop), range(sy.start, sy.stop))
                for next_number in waiting.get((x, y, sz.stop), ())
                if next_number not in queued
            }
            for upper_id in sorted(upper_ids, key=lambda i: (available[i].priority, i)):
                upper = available[upper_id]
                upper_section = upper.stock.section(upper.cell)
                if adaptive[upper_section].any() and not (index.owners[upper_section] >= 0).any():
                    dependent = upper_id
                    break
        batch = [(number, part)]
        if dependent is not None:
            upper = available[dependent]
            batch.append((dependent, upper.stock.place(upper.cell, DEFAULT_COLOR)))
        needs_dependent = (
            adaptive_only and not adaptive[proposal.stock.section(proposal.cell)].any()
        )
        if needs_dependent and dependent is None:
            continue
        reason = index.replace(set(), tuple(part for _, part in batch), cap)
        if reason and len(batch) == 2:
            rejected[f"joint support: {reason}"] += 1
            if needs_dependent:
                continue
            batch.pop()
            reason = index.replace(set(), (part,), cap)
        if reason:
            rejected[reason] += 1
            continue
        queued.update(i for i, _ in batch)
        consumed.update(i for i, _ in batch)
        records = []
        for placement_id, (i, added) in enumerate(batch, start=index.next_id - len(batch)):
            picked = available[i]
            sx, sy, sz = section = picked.stock.section(picked.cell)
            records.append(
                {
                    "part": placement_record(added),
                    "region": picked.region,
                    "tier": picked.tier,
                    "recovered": np.bincount(classes[section].ravel(), minlength=5)[1:].tolist(),
                    "supportParts": sorted(
                        owner
                        for owner in index.links[placement_id]
                        if index.placements[owner].position.z < added.position.z
                    ),
                    "placementId": placement_id,
                }
            )
            for x, y in product(range(sx.start, sx.stop), range(sy.start, sy.stop)):
                for next_number in waiting.pop((x, y, sz.stop), ()):
                    if next_number not in queued:
                        heappush(queue, (available[next_number].priority, next_number))
                        queued.add(next_number)
        accepted.append(records)
    return (
        {
            "proposals": examined,
            "proposalLimit": proposal_limit,
            "limitReached": examined == proposal_limit,
            "optimisticallyReachableProposals": len(available),
            "rejectedByReason": dict(rejected),
            "accepted": accepted,
            "unspentParts": cap - len(index.placements),
        },
        {
            "unreserved": free,
            "rectangle": geometric,
            "directlyAttachable": direct,
            "optimisticallyReachable": reachable,
            "maxRectangleCells": capacity,
            "initialStudPlanes": initial_studs,
            "directRectangleAnchors": direct_anchors,
            "optimisticRectangleAnchors": reachable_anchors,
            "geometricStockShapeOptions": shape_options,
        },
    )
