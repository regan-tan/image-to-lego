"""Bounded, exact-connector dependency witnesses for offline reconstruction."""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from functools import cache
from itertools import combinations, islice, zip_longest

import numpy as np

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.v83_mechanics import (
    AssemblyIndex,
    body_cells,
    body_overlap,
    eligible_parts,
    envelope,
    inside_protection,
)
from app.conversion.v83_palette import PALETTE
from app.conversion.v83_surface import apply_colour
from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD
from app.conversion.v813_coverage import Cell, placement_record, stock_shapes
from app.conversion.v814_retiling import (
    DEFAULT_SEARCH_BUDGET,
    MAX_OWNERS,
    OwnerRegion,
    SearchBudget,
    cells,
    contacts,
)

MAX_DEPTH = 4
MAX_BRANCHES = 5
MAX_TRIAL_POSES = 240
MAX_ROUTES = 3
MAX_OWNER_EXPANSIONS = 2


@dataclass(frozen=True, slots=True)
class RouteLimits:
    depth: int = MAX_DEPTH
    branches: int = MAX_BRANCHES
    proposals: int = MAX_TRIAL_POSES
    witnesses: int = MAX_ROUTES
    owners: int = MAX_OWNERS


DEFAULT_ROUTE_LIMITS = RouteLimits()


@cache
def prototypes(*, specialized: bool = False) -> tuple[BrickPlacement, ...]:
    stock = tuple(shape.place((0, 0, 0), "light_bluish_gray") for shape in stock_shapes())
    if not specialized:
        return stock
    extras: list[BrickPlacement] = []
    for part in eligible_parts(expanded=True).values():
        if part.shape == "rectangular":
            continue
        from app.conversion.v83_palette import verified

        colour = next(c for c in PALETTE if verified(part, c))
        extras.extend(
            apply_colour(BrickPlacement(part, GridPosition(0, 0, 0), angle), colour)
            for angle in (0, 90, 180, 270)
        )
    return (*stock, *extras)


def pose_order(part: BrickPlacement) -> tuple[int, int, int, str, int]:
    p = part.position
    return p.z, p.x, p.y, part.brick_type.part_id, part.orientation_degrees


def near_cell(cell: Cell, stock: tuple[BrickPlacement, ...]) -> Iterator[BrickPlacement]:
    """All translations that cover the cell centre with the reviewed body."""
    x, y, z = cell
    for part in stock:
        for dx, dy, dz in np.argwhere(body_cells(part, positive_volume=False)).tolist():
            yield replace(part, position=GridPosition(x - dx, y - dy, z - dz))


@cache
def _stud_offsets(part: BrickPlacement) -> tuple[Cell, ...]:
    return tuple(p for p, male in sorted(contacts(part)) if male)


def supports_at(receiver: Cell, stock: tuple[BrickPlacement, ...]) -> Iterator[BrickPlacement]:
    x, y, z = receiver
    for part in stock:
        for px, py, pz in _stud_offsets(part):
            if (x - px) % LDU_PER_STUD or (y - py) % LDU_PER_STUD or (z - pz) % LDU_PER_PLATE:
                continue
            yield replace(
                part,
                position=GridPosition(
                    (x - px) // LDU_PER_STUD,
                    (y - py) // LDU_PER_STUD,
                    (z - pz) // LDU_PER_PLATE,
                ),
            )


def blocking_owners(
    index: AssemblyIndex, part: BrickPlacement
) -> tuple[frozenset[int], frozenset[int]]:
    reserved = set(np.unique(index.owners[envelope(part)]).tolist()) - {-1}
    physical = frozenset(i for i in reserved if body_overlap(index.placements[i], part))
    return physical, frozenset(reserved) - physical


def _receivers(part: BrickPlacement) -> list[Cell]:
    return sorted(point for point, male in contacts(part) if not male)


def _fixed_support(index: AssemblyIndex, part: BrickPlacement) -> set[int]:
    possible = {
        int(index.owners[x // LDU_PER_STUD, y // LDU_PER_STUD, z // LDU_PER_PLATE - 1])
        for x, y, z in _receivers(part)
        if z > 0
    } - {-1}
    return {i for i in possible if index.supports(index.placements[i], part)}


def _covered_demand(parts: tuple[BrickPlacement, ...], demand: np.ndarray) -> frozenset[Cell]:
    return frozenset(cell for part in parts for cell in cells(part) if demand[cell])


@dataclass(frozen=True, slots=True)
class Witness:
    parts: tuple[BrickPlacement, ...]
    anchor: int
    blockers: frozenset[int]
    demand: frozenset[Cell]

    def record(self, index: AssemblyIndex) -> dict[str, object]:
        chain = (index.placements[self.anchor], *self.parts)
        return {
            "poses": [placement_record(p) for p in self.parts],
            "anchorOwner": self.anchor,
            "anchorPose": placement_record(chain[0]),
            "blockingOwners": sorted(self.blockers),
            "coverageCentres": sorted(self.demand),
            "positiveBodyAndEnvelopeConflicts": [
                {"physicalOrConservativeBody": sorted(body), "envelopeOnly": sorted(envelope_only)}
                for body, envelope_only in (blocking_owners(index, p) for p in self.parts)
            ],
            "engagementsLdu": [
                sorted({point for point, male in contacts(lower) if male} & set(_receivers(upper)))
                for lower, upper in zip(chain[:-1], chain[1:], strict=True)
            ],
            "grossNewStock": len(self.parts),
        }


def route_witnesses(
    index: AssemblyIndex,
    permission: np.ndarray,
    seed: Cell,
    demand: np.ndarray,
    projected: np.ndarray,
    planes: np.ndarray,
    *,
    limits: RouteLimits = DEFAULT_ROUTE_LIMITS,
    rejections: dict[str, int] | None = None,
) -> tuple[tuple[Witness, ...], int]:
    """Find a few noncolliding chains down to exact studs on surviving stock."""
    poses = 0
    stock = prototypes()
    witnesses: list[Witness] = []
    seen: set[tuple[BrickPlacement, ...]] = set()

    def reject(reason: str) -> None:
        if rejections is not None:
            rejections[reason] = rejections.get(reason, 0) + 1

    # Enumerate possible exterior poses before exploring chains. Do not let the
    # first shape in catalogue order consume the full support proposal budget.
    def screen(part: BrickPlacement) -> frozenset[int] | None:
        if part.position.z <= 0:
            reject("immutable ground or out of bounds")
            return None
        if not inside_protection(part, permission):
            reject("strict positive-volume permission or grid bounds")
            return None
        # The empty-volume bound can skip receiver combinations without an
        # ascending route. Existing inherited anchors may bypass this filter.
        if not _fixed_support(index, part) and not any(
            planes[x // LDU_PER_STUD, y // LDU_PER_STUD, z // LDU_PER_PLATE]
            for x, y, z in _receivers(part)
        ):
            reject("missing optimistic or retained anchor plane")
            return None
        owners = frozenset(np.unique(index.owners[envelope(part)]).tolist()) - {-1}
        if any(
            index.placements[i].position.z == 0
            or index.placements[i].brick_type.shape != "rectangular"
            for i in owners
        ):
            reject("immutable retained owner conflict")
            return None
        return owners

    def priority(
        chain: tuple[BrickPlacement, ...], blocked: frozenset[int]
    ) -> tuple[int, int, int, int]:
        missing = _covered_demand(chain, demand)
        return -sum(bool(projected[c]) for c in missing), -len(missing), len(blocked), len(chain)

    initial: list[tuple[tuple[BrickPlacement, ...], frozenset[int]]] = []
    exterior = (
        part
        for round_ in zip_longest(*(near_cell(seed, (profile,)) for profile in stock))
        for part in round_
        if part is not None
    )
    for part in islice(exterior, limits.proposals // 2):
        poses += 1
        if (blocked := screen(part)) is not None:
            initial.append(((part,), blocked))
    initial.sort(key=lambda node: priority(*node))
    frontier = initial[: limits.branches]
    support_stock = tuple(reversed(stock))
    for depth in range(limits.depth):
        following: list[tuple[tuple[BrickPlacement, ...], frozenset[int]]] = []
        per_node = (limits.proposals - poses) // max(1, (limits.depth - depth - 1) * len(frontier))
        for chain, blocked in frontier:
            bottom = chain[0]
            for anchor in sorted(_fixed_support(index, bottom) - blocked):
                if chain not in seen:
                    witnesses.append(
                        Witness(chain, anchor, blocked, _covered_demand(chain, demand))
                    )
                    seen.add(chain)
            if depth == limits.depth - 1:
                continue
            supports = dict.fromkeys(
                part
                for receiver in _receivers(bottom)
                for part in supports_at(receiver, support_stock)
            )
            for part in islice(supports, per_node):
                poses += 1
                support_blockers = screen(part)
                if support_blockers is None or not index.supports(part, bottom):
                    continue
                united = blocked | support_blockers
                if len(united) <= limits.owners:
                    following.append(((part, *chain), united))
                else:
                    reject("complete owner budget")
        if not following:
            break
        following.sort(key=lambda node: priority(*node))
        frontier = list(dict.fromkeys(following))[: limits.branches]
    witnesses.sort(
        key=lambda entry: (
            priority(entry.parts, entry.blockers),
            tuple(map(pose_order, entry.parts)),
            entry.anchor,
        )
    )
    return tuple(witnesses[: limits.witnesses]), poses


@dataclass(frozen=True, slots=True)
class DependencyRegion:
    problem: OwnerRegion | None
    records: dict[str, object]


def extract_region(
    index: AssemblyIndex,
    routes: tuple[Witness, ...],
    *,
    budget: SearchBudget = DEFAULT_SEARCH_BUDGET,
    owner_expansions: int = MAX_OWNER_EXPANSIONS,
    excluded_owners: frozenset[int] = frozenset(),
) -> DependencyRegion:
    if not routes:
        return DependencyRegion(None, {"excluded": ["no bounded retained-anchor witness"]})
    selected: set[int] = set()
    choices: list[Witness] = []
    excluded: list[dict[str, object]] = []
    reasons: dict[int, list[str]] = defaultdict(list)

    def bounds(parts: list[BrickPlacement]) -> tuple[slice, slice, slice]:
        sections = [envelope(p) for p in parts]
        a, b, c = zip(*sections, strict=True)
        return tuple(
            slice(min(s.start for s in axis), max(s.stop for s in axis)) for axis in (a, b, c)
        )  # type: ignore[return-value]

    def parts_for(owners: set[int], active: list[Witness]) -> list[BrickPlacement]:
        return [index.placements[i] for i in sorted(owners)] + [p for r in active for p in r.parts]

    section = None
    for route in routes:
        owners = selected | set(route.blockers)
        if owners & excluded_owners:
            excluded.append({"anchor": route.anchor, "reason": "immutable inherited material"})
            continue
        if not owners or route.anchor in owners or any(r.anchor in owners for r in choices):
            excluded.append(
                {"anchor": route.anchor, "reason": "no blocking owners or removes retained anchor"}
            )
            continue
        active = [*choices, route]
        extent = bounds(parts_for(owners, active))
        if len(owners) > budget.owners or any(
            s.stop - s.start > n for s, n in zip(extent, budget.extent, strict=True)
        ):
            excluded.append({"anchor": route.anchor, "reason": "owner or existing extent limit"})
            continue
        for owner in route.blockers:
            reasons[owner].append("blocks a desired pose or its exact ascending support")
        choices, selected, section = active, owners, extent
    if section is None:
        return DependencyRegion(None, {"excluded": excluded})

    # Prefer a boundary at an independently supported retained owner. If a
    # dependent has only removed supports, keep it at an explicit preserved
    # boundary unless a complete, nearby, replaceable owner fits in the budget.
    for _ in range(owner_expansions):
        grew = False
        for owner in sorted(set().union(*(index.links[i] for i in selected)) - selected):
            part = index.placements[owner]
            lower = {i for i in index.links[owner] if index.supports(index.placements[i], part)}
            if not lower or not lower <= selected:
                continue
            if owner in {r.anchor for r in choices}:
                continue
            if (
                part.position.z == 0
                or part.brick_type.shape != "rectangular"
                or owner in excluded_owners
            ):
                excluded.append({"owner": owner, "reason": "immutable dependent at boundary"})
                continue
            proposal = selected | {owner}
            extent = bounds(parts_for(proposal, choices))
            if len(proposal) > budget.owners or any(
                s.stop - s.start > n for s, n in zip(extent, budget.extent, strict=True)
            ):
                excluded.append({"owner": owner, "reason": "dependent retained at regional limit"})
                continue
            selected, section = proposal, extent
            reasons[owner].append("every current ascending support is in the blocking owner group")
            grew = True
        if not grew:
            break
    external = []
    for owner in sorted(selected):
        part = index.placements[owner]
        for retained in sorted(index.links[owner] - selected):
            other = index.placements[retained]
            exact = sorted(
                (point, male)
                for point, male in contacts(part)
                if (point, not male) in contacts(other)
            )
            external.append(
                {
                    "owner": owner,
                    "retained": retained,
                    "engagementsLdu": exact,
                    "retainedAscendingSupports": sorted(
                        i
                        for i in index.links[retained] - selected
                        if index.supports(index.placements[i], other)
                    ),
                }
            )
    interference = []
    shared = set()
    for (i, first), (j, second) in combinations(enumerate(choices), 2):
        overlap = set(first.parts) & set(second.parts)
        shared.update(overlap)
        if any(cells(a) & cells(b) for a in first.parts for b in second.parts if a != b):
            interference.append((i, j))
    return DependencyRegion(
        OwnerRegion(section, frozenset(selected), tuple(r.parts for r in choices)),
        {
            "owners": {
                i: {"pose": placement_record(index.placements[i]), "inclusion": why}
                for i, why in sorted(reasons.items())
            },
            "dimensions": [s.stop - s.start for s in section],
            "bounds": [(s.start, s.stop) for s in section],
            "dependencyDepth": max(len(r.parts) for r in choices),
            "retainedInterfaces": external,
            "routes": [r.record(index) for r in choices],
            "unionPossibleDemand": sorted(set().union(*(r.demand for r in choices))),
            "mutuallyConflictingRoutes": interference,
            "sharedCandidateStock": [placement_record(p) for p in sorted(shared, key=pose_order)],
            "excluded": excluded,
        },
    )
