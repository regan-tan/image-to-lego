"""Bounded connector routes and optimistic empty-volume reachability for V8.15."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import product

import numpy as np

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.core import BrickPlacement
from app.conversion.v83_mechanics import AssemblyIndex, body_cells, envelope
from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD
from app.conversion.v813_coverage import Cell, Stock, stock_shapes
from app.conversion.v814_retiling import cells, contacts

MAX_LOCAL_DEPTH = 5
MAX_CONTROL_DEPTH = 64
MAX_ROUTE_BRANCHES = 10
MAX_ROUTE_PROPOSALS = 900
MAX_PLANNED_PARTS = 360


def intrinsic_reachability(permission: np.ndarray) -> np.ndarray:
    """Optimistic ascending rectangular reach from every legal floor receiver."""
    stock = tuple(s.place((0, 0, 0), DEFAULT_COLOR) for s in stock_shapes())
    return ascending_reachability(permission, stock)[0]


def ascending_reachability(
    permission: np.ndarray,
    stock: tuple[BrickPlacement, ...],
    *,
    retained: tuple[BrickPlacement, ...] = (),
) -> tuple[np.ndarray, np.ndarray]:
    """Return optimistic body coverage and available studs on exact vertical planes."""
    reachable = np.zeros_like(permission)
    planes = np.zeros((*permission.shape[:2], permission.shape[2] + 1), dtype=bool)
    planes[:, :, 0] = permission[:, :, 0]
    for part in retained:
        for (x, y, z), male in contacts(part):
            if male:
                planes[x // LDU_PER_STUD, y // LDU_PER_STUD, z // LDU_PER_PLATE] = True
    shapes = []
    for part in stock:
        shape = body_cells(part, positive_volume=True).shape
        nx, ny, nz = (n - d + 1 for n, d in zip(permission.shape, shape, strict=True))
        if min(nx, ny, nz) <= 0:
            continue
        receivers: list[tuple[int, int]] = []
        studs: list[tuple[int, int]] = []
        dz = shape[2]
        for (x, y, z), male in sorted(contacts(part)):
            if (
                x % LDU_PER_STUD != LDU_PER_STUD // 2
                or y % LDU_PER_STUD != LDU_PER_STUD // 2
                or z != (dz * LDU_PER_PLATE if male else 0)
            ):
                raise ValueError("Intrinsic scan requires centred vertical connector planes.")
            (studs if male else receivers).append((x // LDU_PER_STUD, y // LDU_PER_STUD))
        centre = body_cells(part, positive_volume=False)
        legal = np.ones((nx, ny, nz), dtype=bool)
        for x, y, h in np.argwhere(body_cells(part, positive_volume=True)).tolist():
            legal &= permission[x : x + nx, y : y + ny, h : h + nz]
        shapes.append((dz, nx, ny, receivers, studs, centre, legal))
    for z in range(permission.shape[2]):
        for dz, nx, ny, receivers, studs, centre, legal in shapes:
            if z >= legal.shape[2]:
                continue
            anchors = np.zeros((nx, ny), dtype=bool)
            for x, y in receivers:
                anchors |= planes[x : x + nx, y : y + ny, z]
            anchors &= legal[:, :, z]
            for x, y in product(range(centre.shape[0]), range(centre.shape[1])):
                reachable[x : x + nx, y : y + ny, z : z + dz] |= anchors[:, :, None] & centre[x, y]
            for x, y in studs:
                planes[x : x + nx, y : y + ny, z + dz] |= anchors
    return reachable, planes


@dataclass(frozen=True, slots=True)
class Route:
    seed: Cell
    placements: tuple[BrickPlacement, ...]
    fixed_anchor: BrickPlacement | None
    proposals: int
    alternatives: int
    dependents: tuple[BrickPlacement, ...]


def plan_route(
    index: AssemblyIndex,
    permission: np.ndarray,
    seed: Cell,
    priority: np.ndarray,
    reserved: set[BrickPlacement],
    *,
    fixed_layout: bool,
) -> Route:
    """Search down from a useful receiver, using exact compatible poses."""
    small = tuple(stock for stock in stock_shapes() if stock.size[0] * stock.size[1] <= 4)
    reserved_body = set().union(*(cells(p) for p in reserved))
    providers: dict[Cell, set[BrickPlacement]] = defaultdict(set)
    for part in reserved:
        for point, male in contacts(part):
            if male:
                providers[point].add(part)
    control_paths: dict[int, tuple[BrickPlacement, ...]] = {}

    def control_path(owner: int) -> tuple[BrickPlacement, ...]:
        if owner in control_paths:
            return control_paths[owner]
        origin = owner
        path = []
        for _ in range(MAX_CONTROL_DEPTH):
            part = index.placements[owner]
            if part in reserved:
                break
            path.append(part)
            if part.position.z == 0:
                break
            lower = [
                i for i in index.links[owner] if index.placements[i].position.z < part.position.z
            ]
            if not lower:
                return ()
            owner = min(lower, key=lambda i: (index.placements[i].position.z, i))
        else:
            return ()
        control_paths[origin] = tuple(reversed(path))
        return control_paths[origin]

    proposals = 0

    def options(origins: list[tuple[Stock, Cell]], blocked: set[Cell]) -> list[BrickPlacement]:
        nonlocal proposals
        candidates = []
        for stock, origin in origins:
            if proposals == MAX_ROUTE_PROPOSALS:
                break
            proposals += 1
            section = stock.section(origin)
            if any(
                s.start < 0 or s.stop > n for s, n in zip(section, permission.shape, strict=True)
            ):
                continue
            if not permission[section].all() or (
                fixed_layout and (index.owners[section] >= 0).any()
            ):
                continue
            part = stock.place(origin, DEFAULT_COLOR)
            if not cells(part) & (blocked | reserved_body):
                candidates.append(part)
        return candidates

    exterior = options(
        [
            (s, (seed[0] - x, seed[1] - y, seed[2] - h))
            for s in small
            for x, y, h in product(*(range(d) for d in s.size))
        ],
        set(),
    )
    exterior.sort(key=lambda p: (-int(priority[envelope(p)].sum()), p.position.z))
    frontier: list[tuple[BrickPlacement, ...]] = [(p,) for p in exterior[:MAX_ROUTE_BRANCHES]]
    solutions: list[
        tuple[
            tuple[int, ...],
            tuple[BrickPlacement, ...],
            BrickPlacement | None,
            tuple[BrickPlacement, ...],
        ]
    ] = []

    def record(
        prefix: tuple[BrickPlacement, ...],
        chain: tuple[BrickPlacement, ...],
        anchor: BrickPlacement | None,
    ) -> None:
        sequence = (*prefix, *reversed(chain))
        consumers = [chain[0]]
        # The top support may serve several nearby exterior placements.
        # Include only verified consumers with disjoint reserved bodies.
        if len(sequence) >= 2 or anchor is not None:
            provider = sequence[-2] if len(sequence) >= 2 else anchor
            if provider is not None:
                occupied = reserved_body | set().union(*(cells(p) for p in sequence))
                top = envelope(provider)[2].stop
                sx, sy, _ = envelope(provider)
                locations = [
                    (stock, (x - ox, y - oy, top))
                    for stock in small
                    if stock.size[2] == 1
                    for x, y in product(range(sx.start, sx.stop), range(sy.start, sy.stop))
                    for ox, oy in product(range(stock.size[0]), range(stock.size[1]))
                ]
                for extra in options(locations, occupied):
                    if priority[envelope(extra)].any() and index.supports(provider, extra):
                        sequence = (*sequence, extra)
                        consumers.append(extra)
                        break
        benefit = sum(int(priority[envelope(p)].sum()) for p in consumers)
        cost = len(sequence)
        solutions.append(
            ((benefit * 10 // cost, benefit, -cost), sequence, anchor, tuple(consumers))
        )

    for _ in range(MAX_LOCAL_DEPTH):
        following: list[tuple[BrickPlacement, ...]] = []
        for chain in frontier:
            bottom = chain[-1]
            blocked = set().union(*(cells(p) for p in chain))
            if bottom.position.z == 0:
                if not fixed_layout:
                    record((), chain, None)
                continue
            locations: list[tuple[Stock, Cell]] = []
            for point, male in sorted(contacts(bottom)):
                if male:
                    continue
                for anchor in sorted(
                    providers[point],
                    key=lambda p: (
                        p.position.z,
                        p.position.x,
                        p.position.y,
                        p.brick_type.part_id,
                        p.orientation_degrees,
                    ),
                ):
                    if index.supports(anchor, bottom):
                        record((), chain, anchor)
                x, y = (value // LDU_PER_STUD for value in point[:2])
                z = point[2] // LDU_PER_PLATE
                owner = int(index.owners[x, y, z - 1])
                if owner >= 0:
                    anchor = index.placements[owner]
                    if index.supports(anchor, bottom):
                        if fixed_layout:
                            record((), chain, anchor)
                        else:
                            prefix = control_path(owner)
                            if prefix and all(
                                not (cells(p) & (blocked | reserved_body))
                                and permission[envelope(p)].all()
                                for p in prefix
                            ):
                                record(prefix, chain, anchor)
                locations.extend(
                    (stock, (x - ox, y - oy, z - stock.size[2]))
                    for stock in small
                    for ox, oy in product(range(stock.size[0]), range(stock.size[1]))
                )
            for support in options(list(dict.fromkeys(locations)), blocked):
                if index.supports(support, bottom):
                    following.append((*chain, support))
        if not following:
            break
        # Retain alternatives with useful receivers and broad support footprints.
        following.sort(
            key=lambda chain: (
                -int(priority[envelope(chain[0])].sum()),
                -len(contacts(chain[-1])),
                chain[-1].position.z,
            )
        )
        frontier = list(dict.fromkeys(following))[:MAX_ROUTE_BRANCHES]
    if not solutions:
        return Route(seed, (), None, proposals, 0, ())
    _, sequence, selected_anchor, consumers = max(solutions, key=lambda entry: entry[0])
    return Route(seed, sequence, selected_anchor, proposals, len(solutions), consumers)
