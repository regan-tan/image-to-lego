"""Bounded whole-owner rectangular reconstruction for the offline V8 study."""

from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
from time import monotonic
from typing import Any, Literal

import numpy as np
from ortools.sat.python import cp_model

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.core import BrickPlacement
from app.conversion.v83_mechanics import AssemblyIndex, envelope, neighbors
from app.conversion.v89_local import legacy_connectors
from app.conversion.v813_coverage import Cell, Section, placement_record, rectangles, stock_shapes

MAX_EXTENT = (10, 10, 12)
MAX_OWNERS = 24
MAX_CANDIDATES = 650
MAX_EXTRA_PARTS = 6
SUPPORT_LOOKBEHIND_PLATES = 3
SOLVER_SECONDS = 0.6
SOLVER_DETERMINISTIC_SECONDS = 0.08
Method = Literal["greedy", "cp-sat"]
Contact = tuple[Cell, bool]
Interface = tuple[int, Contact]


def cells(part: BrickPlacement) -> frozenset[Cell]:
    x, y, z = envelope(part)
    return frozenset(
        product(range(x.start, x.stop), range(y.start, y.stop), range(z.start, z.stop))
    )


def contacts(part: BrickPlacement) -> set[Contact]:
    return {(connector.position, connector.male) for connector in legacy_connectors(part)}


def neighborhood(
    index: AssemblyIndex, seed: Cell, *, remove: bool
) -> tuple[tuple[slice, slice, slice], set[int]]:
    """Select complete rectangular owners. Expand the box without slicing any owner."""
    x, y, z = seed
    low = np.maximum((x - 2, y - 2, z - 3), (0, 0, 1))
    high = np.minimum((x + 3, y + 3, z + 3), index.allowed.shape)
    initial = tuple(slice(int(a), int(b)) for a, b in zip(low, high, strict=True))
    removed = set()
    if remove:
        for owner in set(index.owners[initial].ravel().tolist()) - {-1}:
            part = index.placements[owner]
            if part.position.z and part.brick_type.shape == "rectangular":
                removed.add(owner)
                box = envelope(part)
                low = np.minimum(low, [s.start for s in box])
                high = np.maximum(high, [s.stop for s in box])
    if len(removed) > MAX_OWNERS or np.any(high - low > MAX_EXTENT):
        raise ValueError("whole-owner regional limit")
    return (
        slice(int(low[0]), int(high[0])),
        slice(int(low[1]), int(high[1])),
        slice(int(low[2]), int(high[2])),
    ), removed


@dataclass(frozen=True, slots=True)
class Candidate:
    part: BrickPlacement
    body: frozenset[Cell]
    lower: tuple[int, ...]
    grounded: bool
    interfaces: frozenset[Interface]


@dataclass(frozen=True, slots=True)
class Restructuring:
    mandatory: np.ndarray
    historical_reinforcement: np.ndarray
    head: np.ndarray
    review: Callable[[set[int], tuple[BrickPlacement, ...]], str | None] | None = None
    require_all_exact_contacts: bool = False


@dataclass(frozen=True, slots=True)
class SearchBudget:
    extent: Cell = MAX_EXTENT
    owners: int = MAX_OWNERS
    growth: int = MAX_EXTRA_PARTS
    solver_seconds: float = SOLVER_SECONDS
    deterministic_seconds: float = SOLVER_DETERMINISTIC_SECONDS


DEFAULT_SEARCH_BUDGET = SearchBudget()


@dataclass(frozen=True, slots=True)
class OwnerRegion:
    bounds: Section
    owners: frozenset[int]
    routes: tuple[tuple[BrickPlacement, ...], ...]


def regional_search(
    index: AssemblyIndex,
    seed: Cell,
    classes: np.ndarray,
    projected: np.ndarray,
    cap: int,
    method: Method,
    *,
    exact: bool = True,
    candidate_limit: int = MAX_CANDIDATES,
    require_savings: bool = False,
    restructuring: Restructuring | None = None,
    region: OwnerRegion | None = None,
    budget: SearchBudget = DEFAULT_SEARCH_BUDGET,
    surface_priority: np.ndarray | None = None,
) -> dict[str, Any]:
    """Search without changing the assembly, then commit one validated transaction."""
    started = monotonic()
    report: dict[str, Any] = {
        "seed": seed,
        "method": method,
        "exactInterfaces": exact,
        "requiresSavings": require_savings,
        "demandPreserving": restructuring is not None,
    }

    def finish(status: str) -> dict[str, Any]:
        return {**report, "status": status, "seconds": monotonic() - started}

    try:
        if region is None:
            section, removed = neighborhood(index, seed, remove=True)
        else:
            section, removed = region.bounds, set(region.owners)
            if len(removed) > budget.owners or any(
                not 0 <= axis.start < axis.stop <= n or axis.stop - axis.start > span
                for axis, n, span in zip(section, index.allowed.shape, budget.extent, strict=True)
            ):
                raise ValueError("whole-owner regional limit")
            for owner in removed:
                owner_part = index.placements[owner]
                if (
                    owner_part.position.z == 0
                    or owner_part.brick_type.shape != "rectangular"
                    or any(
                        s.start < a.start or s.stop > a.stop
                        for s, a in zip(envelope(owner_part), section, strict=True)
                    )
                ):
                    raise ValueError("immutable or partial regional owner")
    except ValueError as exc:
        return finish(str(exc))
    original = {owner: index.placements[owner] for owner in sorted(removed)}
    original_cells = {cell: p.color for p in original.values() for cell in cells(p)}
    mandatory = {
        cell for cell in original_cells if restructuring is None or restructuring.mandatory[cell]
    }
    report.update(
        bounds=[[s.start, s.stop] for s in section],
        removed=[placement_record(p) for p in original.values()],
    )
    if not removed:
        return finish("no removable rectangular owners")
    max_selected = min(cap - len(index.placements) + len(removed), len(removed) + budget.growth)
    if require_savings:
        max_selected = min(max_selected, len(removed) - 1)
    if max_selected < 1:
        return finish("part cap")
    external = {
        other: contacts(index.placements[other])
        for owner in removed
        for other in index.links[owner] - removed
    }
    required: set[Interface] = set()
    for owner, part in original.items():
        original_contacts = contacts(part)
        for other in index.links[owner] - removed:
            for point, male in external[other]:
                if (point, not male) in original_contacts:
                    required.add((other, (point, not male)))
    report["requiredExternalEngagements"] = len(required)
    interface_owners: dict[Contact, set[int]] = defaultdict(set)
    for owner in external:
        for point, male in external[owner]:
            if restructuring is not None or (owner, (point, not male)) in required:
                interface_owners[point, not male].add(owner)
    exact_required = {
        entry
        for entry in required
        if restructuring is None
        or restructuring.require_all_exact_contacts
        or index.placements[entry[0]].position.z == 0
    }
    directions = {(owner, contact[1]) for owner, contact in required}

    owner_grid = index.owners[section]
    free = index.allowed[section] & ((owner_grid < 0) | np.isin(owner_grid, sorted(removed)))
    offset = tuple(s.start for s in section)
    original_stock = set(original.values())
    if len(original_stock) > candidate_limit:
        return finish("candidate limit")
    local_classes = classes[section]
    local_priority = surface_priority[section] if surface_priority is not None else None
    adaptive_cells = (local_classes == 1) | (local_classes == 2)
    support_corridor = adaptive_cells.copy()
    for distance in range(1, SUPPORT_LOOKBEHIND_PLATES + 1):
        support_corridor[:, :, :-distance] |= adaptive_cells[:, :, distance:]
    planned_poses = (
        {
            (p.brick_type.part_id, p.position, p.orientation_degrees)
            for route in region.routes
            for p in route
        }
        if region is not None
        else set()
    )
    ranked = []
    generated = 0
    incompatible_colours = 0
    for stock in stock_shapes():
        for x, y, z in rectangles(free, stock.size):
            body_section = stock.section((x, y, z))
            original_count = int((owner_grid[body_section] >= 0).sum())
            corridor = int(support_corridor[body_section].sum())
            origin = (x + offset[0], y + offset[1], z + offset[2])
            part = stock.place(origin, DEFAULT_COLOR)
            pose_key = (part.brick_type.part_id, part.position, part.orientation_degrees)
            if not (original_count or corridor or pose_key in planned_poses):
                continue
            colours = {original_cells[cell] for cell in cells(part) if cell in original_cells}
            if len(colours) > 1:
                incompatible_colours += 1
                continue
            if colours:
                colour = next(iter(colours))
                if not any(
                    p.color == colour
                    and p.color_id is not None
                    and stock.part.supports_color_id(p.color_id)
                    for p in original.values()
                ):
                    incompatible_colours += 1
                    continue
                part = stock.place(origin, colour)
            elif restructuring is not None:
                # Adjacent retained colour is the prior for unsampled stock.
                nearby = sorted(
                    original.values(),
                    key=lambda p: (
                        abs(p.position.x - origin[0])
                        + abs(p.position.y - origin[1])
                        + abs(p.position.z - origin[2]),
                        p.position.z,
                        p.position.x,
                        p.position.y,
                        p.color,
                    ),
                )
                for neighbor in nearby:
                    if neighbor.color_id is not None and stock.part.supports_color_id(
                        neighbor.color_id
                    ):
                        part = stock.place(origin, neighbor.color)
                        break
            if part in original_stock:
                continue
            generated += 1
            adaptive_count = int(adaptive_cells[body_section].sum())
            rank = (
                -adaptive_count,
                -int(local_priority[body_section].sum()) if local_priority is not None else 0,
                -original_count,
                -corridor,
                stock.part.part_id,
                stock.angle,
                origin,
            )
            ranked.append((rank, part))
    ranked.sort(key=lambda row: row[0])
    slots = candidate_limit - len(original_stock)
    ordinary = original_stock | {part for _, part in ranked[:slots]}
    placements = ordinary
    if restructuring is not None:
        # Find ascending paths before trimming the pool. A consumer and its
        # cheapest supported chain compete for the same finite shortlist.
        pool = original_stock | {part for _, part in ranked}
        routes: dict[BrickPlacement, tuple[BrickPlacement, ...]] = {}
        providers: dict[Cell, list[BrickPlacement]] = defaultdict(list)
        for part in sorted(
            pool,
            key=lambda p: (
                p.position.z,
                p.position.x,
                p.position.y,
                p.brick_type.part_id,
                p.orientation_degrees,
                p.color,
            ),
        ):
            endpoints = contacts(part)
            lower_parts = {
                p
                for point, male in endpoints
                if not male
                for p in providers[point]
                if index.supports(p, part)
            }
            fringe = neighbors(index.owners, envelope(part)) - removed
            if any(index.supports(index.placements[i], part) for i in sorted(fringe)):
                routes[part] = ()
            elif lower_parts:
                predecessor = min(
                    lower_parts,
                    key=lambda p: (
                        len(routes[p]),
                        p.position.x,
                        p.position.y,
                        p.position.z,
                        p.brick_type.part_id,
                        p.orientation_degrees,
                        p.color,
                    ),
                )
                routes[part] = (*routes[predecessor], predecessor)
            if part in routes:
                for point, male in sorted(endpoints):
                    if male:
                        providers[point].append(part)
        placements = original_stock.copy()
        rescued = 0
        for rank, part in ranked:
            if rank[0] == 0:
                break
            if part not in routes:
                continue
            bundle = {*routes[part], part}
            if len(placements | bundle) <= candidate_limit:
                placements.update(bundle)
                rescued += int(bool(bundle - ordinary))
        for _, part in ranked:
            if len(placements) == candidate_limit:
                break
            placements.add(part)
        report.update(
            dependencyBundlesOutsideOrdinaryShortlist=rescued,
            supportedDemandCandidatesOmitted=sum(
                rank[0] < 0 and part in routes and part not in placements for rank, part in ranked
            ),
            demandCandidatesWithDependenciesLost=sum(
                rank[0] < 0
                and part in placements
                and part in routes
                and bool(set(routes[part]) - placements)
                for rank, part in ranked
            ),
        )
    if region is not None:
        pool_by_pose = {
            (p.brick_type.part_id, p.position, p.orientation_degrees): p
            for p in (original_stock | {part for _, part in ranked})
        }
        shortlist = original_stock.copy()
        sizes = []
        omissions = 0
        for planned_route in region.routes:
            keys = {
                (p.brick_type.part_id, p.position, p.orientation_degrees) for p in planned_route
            }
            if not keys <= pool_by_pose.keys():
                omissions += 1
                continue
            bundle = {pool_by_pose[key] for key in keys}
            if len(shortlist | bundle) > candidate_limit:
                omissions += 1
                continue
            shortlist.update(bundle)
            sizes.append(len(bundle))
        for _, part in ranked:
            if len(shortlist) == candidate_limit:
                break
            if part in placements:
                shortlist.add(part)
        placements = shortlist
        report.update(routeBundleSizes=sizes, routeBundlesOmitted=omissions)
    report.update(
        screenedCandidates=generated + len(original_stock),
        omittedByCandidateCap=generated + len(original_stock) - len(placements),
    )
    if local_priority is not None:
        report["candidateColourConflicts"] = incompatible_colours

    candidates: list[Candidate] = []
    studs: dict[Cell, list[int]] = defaultdict(list)
    by_cell: dict[Cell, list[int]] = defaultdict(list)
    by_interface: dict[Interface, list[int]] = defaultdict(list)
    ordered = sorted(
        placements,
        key=lambda p: (
            p.position.z,
            p.position.x,
            p.position.y,
            p.brick_type.part_id,
            p.orientation_degrees,
            p.color,
        ),
    )
    for part in ordered:
        part_contacts = contacts(part)
        lower = {i for point, male in part_contacts if not male for i in studs[point]}
        fringe = neighbors(index.owners, envelope(part)) - removed
        fixed = any(index.supports(index.placements[i], part) for i in sorted(fringe))
        if not (fixed or lower):
            continue
        interfaces = frozenset(
            (owner, contact)
            for contact in part_contacts
            for owner in interface_owners[contact] & fringe
            if index.supports(index.placements[owner], part)
            or index.supports(part, index.placements[owner])
        )
        i = len(candidates)
        body = cells(part)
        candidates.append(Candidate(part, body, tuple(sorted(lower)), fixed, interfaces))
        for cell in sorted(body):
            by_cell[cell].append(i)
        for interface in sorted(interfaces):
            by_interface[interface].append(i)
        for point, male in part_contacts:
            if male:
                studs[point].append(i)
    report.update(
        generatedCandidates=len(placements),
        reachableCandidates=len(candidates),
        candidatePlacements=[placement_record(c.part) for c in candidates],
    )
    if not candidates:
        return finish("no reachable regional stock")

    # Old body cells are mandatory and keep their original manufactured colour.
    # Adaptive gains take priority. Historical backing alone may use spare
    # capacity only when the replacement breaks even or saves parts.
    def gain(body: set[Cell] | frozenset[Cell]) -> tuple[int, int, int]:
        new = body - original_cells.keys()
        adaptive = sum(int(classes[c] in (1, 2)) for c in new)
        visible = sum(int(classes[c] == 1 and projected[c]) for c in new)
        historical = sum(int(classes[c] in (3, 4)) for c in new)
        return adaptive, visible, historical

    weights = [gain(c.body) for c in candidates]
    old_ids = {i for i, c in enumerate(candidates) if c.part in original.values()}
    arrangements: list[tuple[int, ...]] = []
    if method == "cp-sat":
        model = cp_model.CpModel()
        selected = [model.new_bool_var(f"stock_{i}") for i in range(len(candidates))]
        for cell, choices in by_cell.items():
            used = sum(selected[i] for i in choices)
            model.add(used == 1 if cell in mandatory else used <= 1)
        if mandatory - by_cell.keys():
            return finish("required body cell unreachable")
        if exact or restructuring is not None:
            for interface in sorted(exact_required):
                model.add(sum(selected[i] for i in by_interface[interface]) >= 1)
        if restructuring is not None:
            for owner, male in sorted(directions):
                direction_choices = {
                    i
                    for (outside, (_, polarity)), indices in by_interface.items()
                    if outside == owner and polarity == male
                    for i in indices
                }
                model.add(sum(selected[i] for i in sorted(direction_choices)) >= 1)
            for demand_mask in (
                restructuring.historical_reinforcement,
                restructuring.historical_reinforcement & restructuring.head,
            ):
                model.add(
                    sum(
                        sum(int(demand_mask[cell]) for cell in c.body) * var
                        for c, var in zip(candidates, selected, strict=True)
                    )
                    >= sum(int(demand_mask[cell]) for cell in original_cells)
                )
        for i, candidate in enumerate(candidates):
            if not candidate.grounded:
                model.add(selected[i] <= sum(selected[j] for j in candidate.lower))
        count = sum(selected)
        model.add(count <= max_selected)
        adaptive_gain = sum(w[0] * var for w, var in zip(weights, selected, strict=True))
        model.add(count <= len(removed) + budget.growth * adaptive_gain)
        # Lexicographic: adaptive, visible adaptive, stock savings, historical fill.
        regional_cells = int(free.size)
        stock_weight = regional_cells + 1
        visible_weight = stock_weight * (max_selected + 1)
        adaptive_weight = visible_weight * (regional_cells + 1)
        if surface_priority is None:
            objective = [
                a * adaptive_weight + v * visible_weight + h - stock_weight for a, v, h in weights
            ]
        else:
            # The V8.18 ray field estimates possible continuous improvement.
            # Actual authored geometry is evaluated after the finite solve.
            objective = [
                (4 * sum(int(surface_priority[c]) for c in candidate.body) + 4 * a + v)
                * stock_weight
                + h
                - stock_weight
                for candidate, (a, v, h) in zip(candidates, weights, strict=True)
            ]
        model.maximize(sum(score * var for score, var in zip(objective, selected, strict=True)))
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        solver.parameters.random_seed = 0
        solver.parameters.max_time_in_seconds = budget.solver_seconds
        solver.parameters.max_deterministic_time = budget.deterministic_seconds
        status = solver.solve(model)
        report.update(
            solverStatus=solver.status_name(status),
            solverBranches=solver.num_branches,
            solverSeconds=solver.wall_time,
            solverDeterministicSeconds=solver.response_proto.deterministic_time,
            solverObjectiveBound=solver.best_objective_bound,
        )
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            arrangements.append(tuple(i for i, var in enumerate(selected) if solver.value(var)))
    else:
        # Same candidate pool and constraints. Scan supported choices in a fixed
        # priority order, with and without seeding the original whole stock.
        route_support = {
            i for upper, w in zip(candidates, weights, strict=True) if w[0] for i in upper.lower
        }
        for seed_stock in (False, True) if removed else (False,):
            chosen = set(old_ids) if seed_stock else set()
            occupied: set[Cell] = set().union(*(candidates[i].body for i in chosen))
            locked = set().union(*(candidates[i].interfaces for i in chosen))
            while len(chosen) < max_selected:
                eligible = []
                for i, c in enumerate(candidates):
                    if c.body & occupied or not (c.grounded or chosen.intersection(c.lower)):
                        continue
                    a, v, h = weights[i]
                    preserved = len(c.body & original_cells.keys())
                    interface_gain = len(c.interfaces - locked)
                    route = i in route_support
                    if a or preserved or interface_gain or route:
                        eligible.append(((interface_gain, preserved, a, v, route, h, -i), i))
                if not eligible:
                    break
                _, i = max(eligible)
                chosen.add(i)
                occupied.update(candidates[i].body)
                locked.update(candidates[i].interfaces)
            arrangements.append(tuple(sorted(chosen)))

    rejections: Counter[str] = Counter()
    accepted = []
    for arrangement in arrangements:
        chosen_candidates = [candidates[i] for i in arrangement]
        replacement_body = set().union(*(c.body for c in chosen_candidates))
        adaptive, visible, historical = gain(replacement_body)
        net = len(arrangement) - len(removed)
        retained = set().union(*(c.interfaces for c in chosen_candidates))
        reason: str | None
        if len(arrangement) > max_selected:
            reason = "regional part limit"
        elif not mandatory <= replacement_body:
            reason = "lost covered material"
        elif (exact or restructuring is not None) and not exact_required <= retained:
            reason = "lost exact external engagements"
        elif not (adaptive or net < 0 or (net == 0 and historical)):
            reason = "no adaptive gain or part efficiency"
        else:
            parts = tuple(c.part for c in chosen_candidates)
            reason = index.replace(removed, parts, cap, commit=False)
            if reason is None and restructuring is not None and restructuring.review is not None:
                reason = restructuring.review(removed, parts)
            if reason is None:
                accepted.append(((adaptive, visible, -net, historical), parts, retained))
        if reason:
            rejections[reason] += 1
    report["rejections"] = dict(rejections)
    if not accepted:
        return finish("no validated improvement")
    score, parts, retained = max(accepted, key=lambda row: row[0])
    reason = index.replace(removed, parts, cap)
    if reason:
        raise RuntimeError(f"Validated regional arrangement could not commit: {reason}")
    report.update(
        added=[placement_record(p) for p in parts],
        netParts=-score[2],
        adaptiveRecovered=score[0],
        projectedAdaptiveRecovered=score[1],
        historicalOnlyRecovered=score[3],
        preservedExternalEngagements=len(retained & required),
        releasedExternalEngagements=sorted(required - retained),
        introducedExternalEngagements=sorted(retained - required),
        removedOldCellCentres=len(original_cells.keys() - set().union(*(cells(p) for p in parts))),
    )
    return finish("accepted")
