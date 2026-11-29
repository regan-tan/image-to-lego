"""Offline V8.5 foundation construction in the verified stud/plate frame."""

from dataclasses import dataclass, replace

import numpy as np

from app.conversion.connector_evidence import CanonicalDirection
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.geometry_first_v8 import ResourceExhausted
from app.conversion.mechanical_connectors import MechanicalInterfaceKind
from app.conversion.packing_v8 import MechanicalResult
from app.conversion.v83_mechanics import AssemblyIndex, components, eligible_parts, validate_final
from app.conversion.v84_parts import _world_interfaces, v84_supports

FOUNDATION_HEIGHT = 2
TILE_WIDTH, TILE_DEPTH = 4, 2
MAX_FOUNDATION_CELLS = 4096  # horizontal studs, including partial tile padding
MAX_FOUNDATION_OPERATIONS = 65_536  # receiver probes and placement proposals


class FoundationUnavailable(ValueError):
    """A bounded foundation cannot be accepted without changing the subject."""


@dataclass(frozen=True, slots=True)
class Foundation:
    placements: tuple[BrickPlacement, ...]
    permission: np.ndarray
    contacts: dict[int, tuple[int, int]]
    operations: int


def lift(placement: BrickPlacement, plates: int) -> BrickPlacement:
    return replace(placement, position=replace(placement.position, z=placement.position.z + plates))


def build_foundation(
    subject: AssemblyIndex,
    part_cap: int,
    *,
    max_operations: int = MAX_FOUNDATION_OPERATIONS,
    max_footprint_cells: int = MAX_FOUNDATION_CELLS,
    consolidate_bonds: bool = False,
) -> Foundation:
    """Cover one verified receiver per ground placement with bonded plate tiles."""
    if subject.allowed.ndim != 3:
        raise ValueError("Foundation construction requires a three-dimensional source grid.")
    width, depth, _ = subject.allowed.shape
    tiles_x = (width + TILE_WIDTH - 1) // TILE_WIDTH
    tiles_y = (depth + TILE_DEPTH - 1) // TILE_DEPTH
    width, depth = tiles_x * TILE_WIDTH, tiles_y * TILE_DEPTH
    if width * depth > max_footprint_cells:
        raise ResourceExhausted("Padded foundation footprint exceeds the horizontal stud limit.")
    parts = eligible_parts(expanded=True)
    operations = 0

    def count_operation() -> None:
        nonlocal operations
        if operations >= max_operations:
            raise ResourceExhausted("Foundation operation limit reached.")
        operations += 1

    candidates: dict[int, list[tuple[int, int]]] = {}
    blocked = []
    for idx, placement in subject.placements.items():
        if placement.position.z != 0:
            continue
        sites = []
        for receiver in _world_interfaces(placement)[1]:
            count_operation()
            x, y, z = receiver.coordinate
            sx, sy = int(x), int(y)
            if (
                z == 0
                and receiver.direction == CanonicalDirection.NEGATIVE_Z
                and receiver.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
                and 0 <= sx < subject.allowed.shape[0]
                and 0 <= sy < subject.allowed.shape[1]
                and v84_supports(
                    BrickPlacement(parts["3024"], GridPosition(sx, sy, -1), 0), placement
                )
            ):
                sites.append((sx, sy))
        if sites:
            candidates[idx] = sites
        else:
            blocked.append(idx)
    if blocked:
        raise FoundationUnavailable(f"No compatible plane receiver on ground placements {blocked}.")
    if not candidates:
        raise FoundationUnavailable("No ground-contact placements were available.")

    # Prefer contacts sharing a tile with other placements, then use a stable tie break.
    votes = np.zeros((tiles_x, tiles_y), dtype=np.int32)
    for sites in candidates.values():
        for tile in {(x // TILE_WIDTH, y // TILE_DEPTH) for x, y in sites}:
            votes[tile] += 1
    contacts = {
        idx: min(
            sites, key=lambda site: (-votes[site[0] // TILE_WIDTH, site[1] // TILE_DEPTH], site)
        )
        for idx, sites in candidates.items()
    }
    rows: dict[int, list[int]] = {}
    for x, y in contacts.values():
        rows.setdefault(y // TILE_DEPTH, []).append(x // TILE_WIDTH)
    spans = {y: (min(xs), max(xs)) for y, xs in rows.items()}
    # On each row use a contiguous tile span. A common column joins the rows.
    spine = min(
        range(tiles_x),
        key=lambda x: (sum(max(lo - x, x - hi, 0) for lo, hi in spans.values()), x),
    )
    first_row, last_row = min(rows), max(rows)
    tiles = []
    horizontal: set[tuple[int, int]] = set()
    for row in range(first_row, last_row + 1):
        lo, hi = spans.get(row, (spine, spine))
        lo, hi = min(lo, spine), max(hi, spine)
        y = row * TILE_DEPTH
        for col in range(lo, hi + 1):
            x = col * TILE_WIDTH
            tiles.append((x, y, 1))
            if col > lo:
                horizontal.add((x - 1, y))

    bonds = []
    joined_rows: set[int] = set()
    for x, y in sorted(horizontal, key=lambda site: (site[1], site[0])):
        if (x, y) not in horizontal:
            continue
        next_row = (x, y + TILE_DEPTH)
        if consolidate_bonds and next_row in horizontal:
            # One 2x3 plate replaces two horizontal bonds and also joins their rows.
            horizontal.remove(next_row)
            bonds.append((x, y, "3021", 90, 2, 3))
            joined_rows.add(y // TILE_DEPTH + 1)
        else:
            bonds.append((x, y, "3023", 0, 2, 1))
    for row in range(first_row + 1, last_row + 1):
        if row not in joined_rows:
            # A vertical seam bridge sits in an interior column, clear of X seams.
            bonds.append((spine * TILE_WIDTH + 1, row * TILE_DEPTH - 1, "3023", 90, 1, 2))
    if not consolidate_bonds:
        # Preserve the historical export order: row bonds, then its incoming spine link.
        bonds.sort(key=lambda bond: ((bond[1] + bond[3] // 90) // TILE_DEPTH, bond[3], bond[0]))

    added = len(tiles) + max(1, len(bonds))
    remaining = part_cap - len(subject.placements)
    if added > remaining:
        raise FoundationUnavailable(f"Foundation needs {added} parts but only {remaining} remain.")
    permission = np.zeros((width, depth, FOUNDATION_HEIGHT), dtype=bool)
    placements = []
    if not bonds:
        x, y, _ = tiles[0]
        bonds.append((x, y, "3023", 0, 2, 1))
    for x, y, part_id, angle, dx, dy in bonds:
        count_operation()
        permission[x : x + dx, y : y + dy, 0] = True
        placements.append(BrickPlacement(parts[part_id], GridPosition(x, y, 0), angle))
    for x, y, z in tiles:
        count_operation()
        permission[x : x + TILE_WIDTH, y : y + TILE_DEPTH, z] = True
        placements.append(BrickPlacement(parts["3020"], GridPosition(x, y, z), 0))
    return Foundation(tuple(placements), permission, contacts, operations)


def validate_foundation(
    subject: AssemblyIndex, foundation: Foundation, part_cap: int
) -> tuple[tuple[BrickPlacement, ...], MechanicalResult, dict[str, object]]:
    """Validate both scopes before the independent whole-assembly rebuild."""
    original = tuple(subject.placements.values())
    width, depth, height = foundation.permission.shape
    sx, sy, sz = subject.allowed.shape
    if width < sx or depth < sy or height != FOUNDATION_HEIGHT or not foundation.placements:
        raise ValueError("Invalid foundation construction region.")
    combined = np.zeros((width, depth, sz + height), dtype=bool)
    combined[:sx, :sy, height:] = subject.allowed
    combined[:, :, :height] = foundation.permission
    base = AssemblyIndex.build(foundation.placements, foundation.permission, expanded=True)
    if not np.array_equal(base.owners >= 0, foundation.permission):
        raise ValueError("Foundation placement occupancy differs from its permission mask.")
    base_groups = components(base.links)
    if len(base_groups) != 1:
        raise ValueError("Foundation is fragmented.")
    shifted = tuple(lift(part, height) for part in original)
    final = (*shifted, *foundation.placements)
    index = AssemblyIndex.build(final, combined, expanded=True)
    foundation_ids = set(range(len(original), len(final)))
    original_groups = components(subject.links)
    subject_ids = tuple(subject.placements)
    ordinal = {idx: row for row, idx in enumerate(subject_ids)}
    mapped_groups = [{ordinal[idx] for idx in group} for group in original_groups]
    ground_ids = {ordinal[idx] for idx, p in subject.placements.items() if p.position.z == 0}
    missing = sorted(idx for idx in ground_ids if not index.links[idx] & foundation_ids)
    if missing:
        raise ValueError(f"Ground placements failed exact foundation attachment: {missing}.")
    result, checks = validate_final(index, [*mapped_groups, foundation_ids], part_cap)
    if result.exceeds_part_cap:
        raise ValueError("Validated foundation exceeds the part cap.")
    if not result.passed or result.isolated:
        raise ValueError("Final foundation assembly failed mechanical validation.")
    if any(
        subject.links[idx] != {subject_ids[j] for j in index.links[row] - foundation_ids}
        for row, idx in enumerate(subject_ids)
    ):
        raise ValueError("Translated subject changed an original internal connector edge.")
    checks.pop("originalPartitionPreserved")
    checks.update(
        originalComponents=len(original_groups),
        foundationComponents=len(base_groups),
        attachedOriginalComponents=len(original_groups),
        attachedGroundPlacements=len(ground_ids),
        interfaceEdges=sum(len(index.links[idx] & foundation_ids) for idx in ground_ids),
        originalInternalEdgesPreserved=True,
    )
    return final, result, checks


def completion(
    target: np.ndarray, subject_occupancy: np.ndarray, mechanics: MechanicalResult
) -> dict[str, object]:
    missing = int(np.count_nonzero(target & ~subject_occupancy))
    mechanical = mechanics.passed and mechanics.isolated == 0
    reasons = []
    if missing:
        reasons.append(f"{missing} uncovered target cells")
    if not mechanics.passed:
        reasons.append("Mechanical acceptance gates not met")
    target_count = int(np.count_nonzero(target))
    return {
        "status": "incomplete" if reasons else "completed",
        "remainingRequirements": reasons,
        "missingTargetCells": missing,
        "targetCoverage": (target_count - missing) / target_count if target_count else None,
        "mechanicallyConnectedApproximation": mechanical,
    }
