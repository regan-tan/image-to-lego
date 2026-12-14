"""Layer-local rectangular construction and independent mechanical checks."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import numpy as np

from app.conversion import core
from app.conversion.buildability import _component_sizes, directly_supports
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.mechanical_connectors import (
    MechanicalEvaluationStatus,
    mechanical_evaluation_status,
)
from app.conversion.part_catalogue import FITTER_PARTS, PART_BY_ID, LegoPart

MAX_PARTS = 10_000
DEFAULT_MAX_OPERATIONS = 2_000_000
EXPANDED_PART_IDS = ("3009", "3008", "2456", "3007", "3666", "3460", "3795", "3034")


class CandidateProtectionLimit(Exception):
    """Opt-in candidate protection exhausted its bounded work."""


@dataclass(frozen=True, slots=True)
class PackingResult:
    placements: tuple[core.BrickPlacement, ...]
    operations: int
    stop_reason: str | None
    constructed_reservations: tuple[core.BrickPlacement, ...] = ()


@dataclass(frozen=True, slots=True)
class MechanicalResult:
    occupancy: np.ndarray
    collision_pairs: int
    out_of_bounds: int
    unevaluated: int
    protected_cells_filled: int
    exceeds_part_cap: bool
    unsupported: int
    ungrounded: int
    connection_edges: int
    isolated: int
    components: int
    largest_component_fraction: float

    @property
    def passed(self) -> bool:
        return (
            self.components == 1
            and not self.collision_pairs
            and not self.out_of_bounds
            and not self.unevaluated
            and not self.protected_cells_filled
            and not self.exceeds_part_cap
            and not self.unsupported
            and not self.ungrounded
        )


def structural_parts() -> tuple[LegoPart, ...]:
    color = COLORS_BY_KEY[DEFAULT_COLOR]
    return tuple(
        part
        for part in FITTER_PARTS
        if part.family in {"brick", "plate"}
        and part.shape == "rectangular"
        and mechanical_evaluation_status(part) is MechanicalEvaluationStatus.VERIFIED
        and part.supports_color_id(color.color_id)
    )


def pack_volume(
    target: np.ndarray,
    *,
    stock_configuration: Literal["historical", "expanded"] = "historical",
    color_key: str = DEFAULT_COLOR,
    max_parts: int = MAX_PARTS,
    max_operations: int = DEFAULT_MAX_OPERATIONS,
    permission: np.ndarray | None = None,
    volume_first: bool = False,
    future_reinforcement: np.ndarray | None = None,
    reserved: tuple[core.BrickPlacement, ...] = (),
    geometry_scorer: Callable[[core.BrickPlacement], float] | None = None,
    placement_accepted: Callable[[core.BrickPlacement], None] | None = None,
    candidate_allowed: Callable[[core.BrickPlacement], bool] | None = None,
) -> PackingResult:
    """Cover cells bottom-up. Each anchor looks at a bounded set of rectangles."""
    if not 0 < max_parts <= MAX_PARTS or max_operations <= 0:
        raise core.ConversionError(
            f"Use a part cap from 1 to {MAX_PARTS} and positive work limits."
        )
    parts = structural_parts()
    if stock_configuration == "expanded":
        parts += tuple(PART_BY_ID[part_id] for part_id in EXPANDED_PART_IDS)
    elif stock_configuration != "historical":
        raise ValueError("Unknown conventional stock configuration.")
    color = COLORS_BY_KEY.get(color_key)
    if color is None or any(not part.supports_color_id(color.color_id) for part in parts):
        raise ValueError("Colour is not verified for the selected stock.")
    shapes = sorted(
        (
            (part, rotation, dx, dy, part.height_plates)
            for part in parts
            for rotation, dx, dy in (
                ((0, part.length_studs, part.width_studs),)
                if part.length_studs == part.width_studs
                else (
                    (0, part.length_studs, part.width_studs),
                    (90, part.width_studs, part.length_studs),
                )
            )
        ),
        key=lambda shape: (-shape[2] * shape[3] * shape[4], shape[0].part_id, shape[1]),
    )
    width, depth, height = target.shape
    available = target.copy()
    stock = available if permission is None else permission.copy()
    if stock.shape != target.shape or np.any(target & ~stock):
        raise ValueError("Packing demand must be within material permission.")
    future = None
    bridge_options = None
    if future_reinforcement is not None:
        if future_reinforcement.shape != target.shape or np.any(future_reinforcement & ~stock):
            raise ValueError("Future reinforcement must be within material permission.")
        # A stud opportunity at the actual next connector plane can serve
        # direct demand or a legal 1x2 plate reaching an adjacent overhang.
        future = target.astype(np.int8) + future_reinforcement
        bridge_options = np.zeros_like(target)
        for axis in (0, 1):
            left, right = [slice(None)] * 3, [slice(None)] * 3
            left[axis], right[axis] = slice(None, -1), slice(1, None)
            a, b = tuple(left), tuple(right)
            legal = stock[a] & stock[b]
            bridge_options[a] |= legal & target[b] & ~target[a]
            bridge_options[b] |= legal & target[a] & ~target[b]
    owners = np.zeros(target.shape, dtype=np.int32)
    placements: list[core.BrickPlacement] = []
    locked = np.zeros_like(target) if reserved else None
    reservations: dict[int, list[tuple[core.BrickPlacement, tuple[slice, slice, slice]]]] = {}
    shape_sizes = {(p, r): (dx, dy, dz) for p, r, dx, dy, dz in shapes}
    for placement in reserved:
        dx, dy, dz = shape_sizes[placement.brick_type, placement.orientation_degrees]
        x, y, z = placement.position.x, placement.position.y, placement.position.z
        body = (slice(x, x + dx), slice(y, y + dy), slice(z, z + dz))
        if (
            locked is None
            or min(x, y, z) < 0
            or x + dx > width
            or y + dy > depth
            or z + dz > height
            or locked[body].any()
            or not stock[body].all()
        ):
            raise ValueError("Packing reservation overlaps forbidden or reserved stock.")
        locked[body] = True
        reservations.setdefault(z, []).append((placement, body))
    constructed: list[core.BrickPlacement] = []
    parents = [0]  # Owner zero means no part.

    def component(owner: int) -> int:
        while parents[owner] != owner:
            parents[owner] = parents[parents[owner]]
            owner = parents[owner]
        return owner

    operations = 0

    def install(placement: core.BrickPlacement, body: tuple[slice, slice, slice]) -> None:
        placements.append(placement)
        owner = len(placements)
        parents.append(owner)
        x_slice, y_slice, z_slice = body
        if z_slice.start:
            touches = set(owners[x_slice, y_slice, z_slice.start - 1].ravel().tolist()) - {0}
            for lower_owner in touches:
                parents[component(lower_owner)] = owner
        available[body] = False
        stock[body] = False
        owners[body] = owner
        if placement_accepted is not None:
            placement_accepted(placement)

    for z in range(height):
        below = owners[:, :, z - 1] if z else None
        supported = below > 0 if below is not None else np.ones((width, depth), dtype=bool)
        for placement, body in reservations.get(z, ()):
            if len(placements) == max_parts:
                return PackingResult(tuple(placements), operations, "part cap", tuple(constructed))
            if locked is not None:
                locked[body] = False
            if supported[body[:2]].any():
                install(placement, body)
                constructed.append(placement)
        # Try overhang cells before their possible anchors get consumed by smaller parts.
        layer = available[:, :, z]
        seam_x = np.zeros(layer.shape, dtype=bool)
        seam_y = np.zeros(layer.shape, dtype=bool)
        if below is not None:
            joinable = layer & supported
            across_x = joinable[:-1, :] & joinable[1:, :] & (below[:-1, :] != below[1:, :])
            across_y = joinable[:, :-1] & joinable[:, 1:] & (below[:, :-1] != below[:, 1:])
            seam_x[1:, :] = across_x
            seam_y[:, 1:] = across_y
        directions = (
            layer & ~supported,
            seam_x & seam_y,
            seam_x ^ seam_y,
            layer & supported & ~(seam_x | seam_y),
        )
        for anchors in directions:
            xys = np.argwhere(anchors.T) if z % 2 == 0 else np.argwhere(anchors)
            for first, second in xys.tolist():
                x, y = (second, first) if z % 2 == 0 else (first, second)
                if not available[x, y, z]:
                    continue
                best: tuple[LegoPart, int, int, int, int, int, int] | None = None
                best_score: tuple[float, ...] = (-1, -1, -1, -1, -1, -1, -1, -1)
                for part, rotation, dx, dy, dz in shapes:
                    if z + dz > height:
                        continue
                    for lx in range(max(0, x + 1 - dx), min(x, width - dx) + 1):
                        for ly in range(max(0, y + 1 - dy), min(y, depth - dy) + 1):
                            if operations >= max_operations:
                                return PackingResult(
                                    tuple(placements),
                                    operations,
                                    "operation limit",
                                    tuple(constructed),
                                )
                            operations += 1
                            footprint = (slice(lx, lx + dx), slice(ly, ly + dy))
                            body = (*footprint, slice(z, z + dz))
                            if not np.all(stock[body]) or (
                                locked is not None and locked[body].any()
                            ):
                                continue
                            contact_mask = supported[footprint]
                            contacts = int(np.count_nonzero(contact_mask))
                            if not contacts:
                                continue
                            if candidate_allowed is not None:
                                candidate = core.BrickPlacement(
                                    part,
                                    core.GridPosition(lx, ly, z),
                                    rotation,
                                    color.key,
                                    color.color_id,
                                    color.name,
                                    color.hex,
                                )
                                try:
                                    if not candidate_allowed(candidate):
                                        continue
                                except CandidateProtectionLimit:
                                    return PackingResult(
                                        tuple(placements),
                                        operations,
                                        "candidate protection limit",
                                        tuple(constructed),
                                    )
                            seams = 0
                            joins = 0
                            if below is not None:
                                lower_owners = set(below[footprint][contact_mask].tolist())
                                seams = len(lower_owners) - 1
                                if seams:
                                    joins = len({component(owner) for owner in lower_owners}) - 1
                            size = dx * dy * dz
                            rotation_preference = int((rotation == 90) == bool(z % 2))
                            geometry_bonus = 0.0
                            if geometry_scorer is not None:
                                geometry_bonus = geometry_scorer(
                                    core.BrickPlacement(
                                        part,
                                        core.GridPosition(lx, ly, z),
                                        rotation,
                                        color.key,
                                        color.color_id,
                                        color.name,
                                        color.hex,
                                    )
                                )
                            if future is not None and bridge_options is not None:
                                covered = int(future[body][available[body]].sum())
                                destinations = 0
                                if z + dz < height:
                                    plane = (*footprint, z + dz)
                                    open_plane = stock[plane]
                                    destinations = int(future[plane][open_plane].sum())
                                    destinations += int((bridge_options[plane] & open_plane).sum())
                                score = (
                                    covered + destinations,
                                    covered,
                                    joins,
                                    size,
                                    seams,
                                    contacts,
                                    rotation_preference,
                                    geometry_bonus,
                                )
                            elif volume_first:
                                covered = int(np.count_nonzero(available[body]))
                                score = (
                                    covered,
                                    size,
                                    joins,
                                    dx * dy - contacts,
                                    seams,
                                    contacts,
                                    rotation_preference,
                                    geometry_bonus,
                                )
                            else:
                                score = (
                                    dx * dy - contacts,
                                    joins,
                                    size,
                                    seams,
                                    contacts,
                                    rotation_preference,
                                    0,
                                    geometry_bonus,
                                )
                            # Geometry is intentionally the leading criterion only when
                            # the experiment supplies a scorer. Hard permission and
                            # mechanical checks above still decide eligibility.
                            ranked_score = (
                                (geometry_bonus, *score) if geometry_scorer is not None else score
                            )
                            if ranked_score > best_score:
                                best = (part, rotation, lx, ly, dx, dy, dz)
                                best_score = ranked_score
                if best is None:
                    continue
                if len(placements) == max_parts:
                    return PackingResult(
                        tuple(placements), operations, "part cap", tuple(constructed)
                    )
                part, rotation, lx, ly, dx, dy, dz = best
                install(
                    core.BrickPlacement(
                        part,
                        core.GridPosition(lx, ly, z),
                        rotation,
                        color.key,
                        color.color_id,
                        color.name,
                        color.hex,
                    ),
                    (slice(lx, lx + dx), slice(ly, ly + dy), slice(z, z + dz)),
                )
    reason = "uncovered target cells" if np.any(available) else None
    return PackingResult(tuple(placements), operations, reason, tuple(constructed))


def validate_assembly(
    placements: tuple[core.BrickPlacement, ...], allowed: np.ndarray, max_parts: int
) -> MechanicalResult:
    """Rebuild exact nominal body occupancy and use repo connector matching on local pairs."""
    catalogue = {part.part_id: part for part in structural_parts()}
    width, depth, height = allowed.shape
    owners = np.full(allowed.shape, -1, dtype=np.int32)
    shared_cells: dict[tuple[int, int, int], set[int]] = {}
    adjacency: dict[int, set[int]] = {}
    grounded: set[int] = set()
    collisions = out_of_bounds = unevaluated = unsupported = edges = 0
    ordered = sorted(placements, key=lambda placement: placement.position.z)
    for index, placement in enumerate(ordered):
        part = placement.brick_type
        rotation = placement.orientation_degrees
        if part != catalogue.get(part.part_id) or rotation not in (0, 90, 180, 270):
            unevaluated += 1
            continue
        x, y, z = placement.position.x, placement.position.y, placement.position.z
        dx, dy = part.length_studs, part.width_studs
        if rotation in (90, 270):
            dx, dy = dy, dx
        top = z + part.height_plates
        if min(x, y, z) < 0 or x + dx > width or y + dy > depth or top > height:
            out_of_bounds += 1
            continue
        body = owners[x : x + dx, y : y + dy, z:top]
        if np.any(body >= 0):
            overlaps: set[int] = set()
            for local_x, local_y, local_z in np.argwhere(body >= 0).tolist():
                cell = (x + local_x, y + local_y, z + local_z)
                previous = shared_cells.setdefault(cell, {int(owners[cell])})
                overlaps.update(previous)
                previous.add(index)
            collisions += len(overlaps)
            body[body < 0] = index
            continue
        body[:] = index
        adjacency[index] = set()
        if z == 0:
            grounded.add(index)
            continue
        for lower in np.unique(owners[x : x + dx, y : y + dy, z - 1]).tolist():
            if lower in adjacency and directly_supports(ordered[lower], placement):
                adjacency[index].add(lower)
                adjacency[lower].add(index)
                edges += 1
        if not adjacency[index]:
            unsupported += 1
        if adjacency[index] & grounded:
            grounded.add(index)
    groups = _component_sizes(adjacency)
    occupied = owners >= 0
    return MechanicalResult(
        occupancy=occupied,
        collision_pairs=collisions,
        out_of_bounds=out_of_bounds,
        unevaluated=unevaluated,
        protected_cells_filled=int(np.count_nonzero(occupied & ~allowed)),
        exceeds_part_cap=len(placements) > max_parts,
        unsupported=unsupported,
        ungrounded=len(placements) - len(grounded),
        connection_edges=edges,
        isolated=sum(not neighbors for neighbors in adjacency.values()),
        components=len(groups),
        largest_component_fraction=max(groups, default=0) / len(placements) if placements else 0.0,
    )
