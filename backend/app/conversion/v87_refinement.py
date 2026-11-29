"""Exterior-first repair within the historical V8.6 source protection."""

from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from time import monotonic

import numpy as np
from trimesh.triangles import closest_point

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v8_visuals import rasterize
from app.conversion.v83_mechanics import (
    LEGAL_ROTATIONS,
    AssemblyIndex,
    body_cells,
    eligible_parts,
    envelope,
    inside_protection,
)
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v83_refinement import ray_crop
from app.conversion.v83_surface import (
    MISSING_RAY_COST_MM,
    SurfaceEvidence,
    View,
    apply_colour,
    face_normals,
)
from app.conversion.v84_reconstruction import (
    MAX_REMOVED_PARTS,
    Cell,
    _ray_points,
    _rectangular_shapes,
    _triangles,
    pose_record,
    repack,
)
from app.conversion.v86_inspection import COMPARISON_WIDTH_MM

MAX_SEEDS = 1100
MAX_OPTIONS = 12000
MAX_RAY_TRIALS = 155
MAX_RAY_TRIALS_PER_SEED = 3
MAX_SUPPORT_DROP_PLATES = 5
MAX_SUPPORT_FRONTIER = 8
MAX_CAVITY_CELLS_PER_PATCH = 8
MAX_CAVITY_CELLS_TOTAL = 420
MAX_SHELL_CELLS_TRIMMED_PER_PATCH = 4
MIN_CHANGED_RAYS = 3
MIN_GAIN_MM_RAYS = 1.0
RAY_TOLERANCE_MM = 1e-6
COMPARISON_CAP_MM = 64 * CELL_MM[0] * MISSING_RAY_COST_MM / COMPARISON_WIDTH_MM
HEAD_WEIGHT = 3
BAR_PARTS = (("3024", "3005"), ("3023", "3004"), ("3623", "3622"), ("3710", "3010"))
CARDINAL_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))

Placement = core.BrickPlacement
Trial = tuple[float, set[int], tuple[Placement, ...], dict[str, object]]


@dataclass(frozen=True, slots=True)
class RepairMasks:
    shell: np.ndarray
    reinforcement: np.ndarray
    hollow: np.ndarray
    observed: np.ndarray
    baseline_occupied: np.ndarray


def seed_order(
    index: AssemblyIndex, masks: RepairMasks, full: SurfaceEvidence, head: SurfaceEvidence
) -> Iterator[tuple[Cell, bool]]:
    """Rank exposed recesses by ray area and brick excess by cumulative depth error."""
    gaps: Counter[Cell] = Counter()
    excess: Counter[Cell] = Counter()
    for evidence, weight in ((full, 1), (head, HEAD_WEIGHT)):
        for view in evidence.views.values():
            source, body = view.source, view.assembly
            shared = source.visible & body.visible
            difference = np.zeros_like(body.depth)
            np.subtract(body.depth, source.depth, out=difference, where=shared)
            for shallow in (True, False):
                if shallow:
                    frame = source
                    mask = source.visible & (~body.visible | (difference < -1))
                else:
                    frame = body
                    mask = body.visible & (~source.visible | (difference > 1))
                ys, xs = np.nonzero(mask)
                points = _ray_points(frame.depth, ys, xs, view)
                offsets: tuple[float, ...]
                if shallow:
                    # A continuous crossing can fall right outside the V8.6 target.
                    # Look one plate/stud further along the ray for permissible stock.
                    offsets = (1e-5, 1.0, float(np.abs(view.camera.basis[2]) @ CELL_MM))
                    wanted = masks.shell & ~masks.baseline_occupied
                else:
                    offsets = (1e-5,)
                    wanted = masks.baseline_occupied
                outstanding = np.ones(len(points), dtype=bool)
                votes = weight * np.where(
                    shared[ys, xs],
                    np.minimum(np.abs(difference[ys, xs]), COMPARISON_CAP_MM),
                    COMPARISON_CAP_MM,
                )
                for offset in offsets:
                    cells = np.floor((points - offset * view.camera.basis[2]) / CELL_MM).astype(int)
                    inside = ((cells >= 0) & (cells < wanted.shape)).all(axis=1) & outstanding
                    valid = np.flatnonzero(inside)
                    chosen = valid[wanted[tuple(cells[valid].T)]]
                    weights = votes[chosen]
                    if shallow:
                        weights = weights * (1 + masks.observed[tuple(cells[chosen].T)])
                    unique, inv = np.unique(cells[chosen], axis=0, return_inverse=True)
                    totals = np.bincount(inv, weights)
                    counts = gaps if shallow else excess
                    for cell, total in zip(unique.tolist(), totals.tolist(), strict=True):
                        counts[tuple(cell)] += total
                    outstanding[chosen] = False
    gap_order = iter(sorted(gaps, key=lambda cell: (-gaps[cell], cell)))
    excess_order = iter(sorted(excess, key=lambda cell: (-excess[cell], cell)))
    for _ in range(MAX_SEEDS):
        gap = next(gap_order, None)
        trim = next(excess_order, None)
        if gap is None and trim is None:
            break
        if gap is not None:
            yield gap, True
        if trim is not None:
            yield trim, False


def _placement(part_id: str, cell: Cell, rotation: int = 0) -> Placement:
    return core.BrickPlacement(
        eligible_parts(expanded=True)[part_id], core.GridPosition(*cell), rotation
    )


def _in_grid(part: Placement, shape: tuple[int, ...]) -> bool:
    return all(0 <= s.start < s.stop <= n for s, n in zip(envelope(part), shape, strict=True))


def _empty_stock(index: AssemblyIndex, part: Placement) -> bool:
    return (
        _in_grid(part, index.allowed.shape)
        and inside_protection(part, index.allowed)
        and not (index.owners[envelope(part)] >= 0).any()
    )


def _base_connects(index: AssemblyIndex, part: Placement) -> bool:
    x, y, z = envelope(part)
    if z.start == 0:
        return False  # Retain the original subject-to-foundation interface.
    lower_ids = set(np.unique(index.owners[x, y, z.start - 1]).tolist()) - {-1}
    return any(index.supports(index.placements[i], part) for i in sorted(lower_ids))


def supports_for(index: AssemblyIndex, exterior: Placement) -> Iterator[tuple[Placement, ...]]:
    """Try existing studs, vertical infill, and one bonded plate bridging to a nearby stud."""
    if _base_connects(index, exterior):
        yield ()
        return
    x, y, z = envelope(exterior)
    for i in range(x.start, x.stop):
        for j in range(y.start, y.stop):
            bottom = z.start
            for drop in range(1, min(MAX_SUPPORT_DROP_PLATES, bottom - 1) + 1):
                height = bottom - drop
                column = _placement("3024", (i, j, height))
                for dx, dy in CARDINAL_STEPS:
                    bridge = _placement(
                        "3023", (min(i, i + dx), min(j, j + dy), height), 90 if dy else 0
                    )
                    if _empty_stock(index, bridge) and _base_connects(index, bridge):
                        rest = _column(i, j, height + 1, bottom)
                        if all(_empty_stock(index, p) for p in rest):
                            yield (bridge, *rest)
                if not _empty_stock(index, column):
                    break
                infill = _column(i, j, height, bottom)
                if _base_connects(index, infill[0]):
                    yield infill
                    break
    # Descend through bonded 1x2 steps when the anchor is laterally offset.
    frontier: list[tuple[Placement, tuple[Placement, ...]]] = [(exterior, ())]
    for _ in range(MAX_SUPPORT_DROP_PLATES):
        next_frontier: dict[Placement, tuple[Placement, ...]] = {}
        for upper, chain in frontier:
            sx, sy, sz = envelope(upper)
            if sz.start <= 1:
                continue
            for i in range(sx.start, sx.stop):
                for j in range(sy.start, sy.stop):
                    for dx, dy in ((0, 0), *CARDINAL_STEPS):
                        part = _placement(
                            "3023" if dx or dy else "3024",
                            (min(i, i + dx), min(j, j + dy), sz.start - 1),
                            90 if dy else 0,
                        )
                        if (
                            part in next_frontier
                            or not _empty_stock(index, part)
                            or not index.supports(part, upper)
                        ):
                            continue
                        path = (part, *chain)
                        if _base_connects(index, part):
                            yield path
                            return
                        if len(next_frontier) < MAX_SUPPORT_FRONTIER:
                            next_frontier[part] = path
        if not next_frontier:
            break
        frontier = list(next_frontier.items())


def _column(x: int, y: int, start: int, stop: int) -> tuple[Placement, ...]:
    parts = []
    for z in range(start, stop, 3):
        left = stop - z
        if left >= 3:
            parts.append(_placement("3005", (x, y, z)))
        else:
            parts.extend(_placement("3024", (x, y, k)) for k in range(z, stop))
    return tuple(parts)


def specialized_options(
    cell: Cell, missing: bool, points: np.ndarray, normals: np.ndarray
) -> list[tuple[float, Placement]]:
    """Rank exact reviewed hulls by nearby samples and agreeing face normals."""
    x, y, z = cell
    if not len(points):
        return []
    options = []
    for part in eligible_parts(expanded=True).values():
        if part.shape == "rectangular":
            continue
        for angle in LEGAL_ROTATIONS:
            dx, dy = (
                (part.width_studs, part.length_studs)
                if angle % 180
                else (part.length_studs, part.width_studs)
            )
            for i in range(dx):
                for j in range(dy):
                    bottom = z if missing else z + 1 - part.height_plates
                    if bottom <= 0:
                        continue
                    placement = _placement(part.part_id, (x - i, y - j, bottom), angle)
                    triangles = _triangles(placement)
                    vectors = face_normals(triangles)
                    nearest = closest_point(  # type: ignore[no-untyped-call]
                        np.tile(triangles, (len(points), 1, 1)),
                        np.repeat(points, len(triangles), axis=0),
                    ).reshape(len(points), len(triangles), 3)
                    distance = np.linalg.norm(nearest - points[:, None], axis=2)
                    alignment = np.clip(normals @ vectors.T, -1, 1)
                    score = float((distance + 2 * (1 - alignment)).min(axis=1).mean())
                    options.append((score, placement))
    return sorted(options, key=lambda option: option[0])


def _trim_stock(part: Placement, cell: Cell) -> Iterator[tuple[Placement, ...]]:
    """Split a brick only when at least one layer can take a different physical contour."""
    x, y, z = envelope(part)
    if part.brick_type.shape != "rectangular" or part.brick_type.height_plates != 3:
        return
    top = z.stop - 1
    for trim_depth in (1, 2):
        # Keep the lower material; remove stock only at this visible column.
        stock = {
            (i, j, k)
            for i in range(x.start, x.stop)
            for j in range(y.start, y.stop)
            for k in range(z.start, z.stop)
            if (i, j) != cell[:2] or k <= top - trim_depth
        }
        plates = []
        while stock:
            i, j, k = min(stock, key=lambda c: (c[2], c[1], c[0]))
            for plate, angle, dx, dy, height in _rectangular_shapes():
                if height != 1:
                    continue
                cells = {(a, b, k) for a in range(i, i + dx) for b in range(j, j + dy)}
                if cells <= stock:
                    plates.append(Placement(plate, core.GridPosition(i, j, k), angle))
                    stock -= cells
                    break
        yield tuple(plates)


def _body_material(parts: tuple[Placement, ...]) -> set[Cell]:
    cells: set[Cell] = set()
    for part in parts:
        x, y, z = envelope(part)
        local = np.argwhere(body_cells(part, positive_volume=False)) + (x.start, y.start, z.start)
        cells.update(tuple(c) for c in local.tolist())
    return cells


def _local_depth(
    index: AssemblyIndex,
    removed: set[int],
    added: tuple[Placement, ...],
    frames: tuple[dict[str, View], ...],
) -> tuple[list[float], list[float], list[int], list[int], int]:
    before = [_triangles(index.placements[i]) for i in sorted(removed)]
    after = [_triangles(p) for p in added]
    return local_triangle_depth(index, removed, before, after, frames)


def local_triangle_depth(
    index: AssemblyIndex,
    removed: set[int],
    before: list[np.ndarray],
    after: list[np.ndarray],
    frames: tuple[dict[str, View], ...],
) -> tuple[list[float], list[float], list[int], list[int], int]:
    """Score reviewed body triangles against the same frozen V8.7 local rays."""
    changed = np.concatenate((*before, *after))
    low = np.maximum(0, np.floor(changed.min(axis=(0, 1)) / CELL_MM).astype(int) - 1)
    high = np.ceil(changed.max(axis=(0, 1)) / CELL_MM).astype(int) + 1
    gains, frozen, missing_changes, excess_changes = [], [], [], []
    ray_count = 0
    for region in frames:
        gain = raw = 0.0
        missing_change = excess_change = 0
        for view in region.values():
            crop = ray_crop(changed, view.camera)
            if crop is None:
                continue
            window, camera = crop
            axis = int(np.argmax(np.abs(camera.basis[2])))
            slab = tuple(slice(None) if i == axis else slice(low[i], high[i]) for i in range(3))
            retained = [
                _triangles(index.placements[i])
                for i in np.unique(index.owners[slab]).tolist()
                if i >= 0 and i not in removed
            ]
            base = rasterize(np.concatenate(retained), camera).depth if retained else -np.inf
            old_depth = (
                np.maximum(base, rasterize(np.concatenate(before), camera).depth)
                if before
                else base
            )
            new_depth = np.maximum(base, rasterize(np.concatenate(after), camera).depth)
            old_depth = np.broadcast_to(old_depth, new_depth.shape)
            changed_rays = ~np.isclose(old_depth, new_depth, rtol=0, atol=RAY_TOLERANCE_MM)
            ray_count += int(changed_rays.sum())
            source = view.source.depth[window][changed_rays]
            old = old_depth[changed_rays]
            new = new_depth[changed_rays]
            src_present, old_present, new_present = map(np.isfinite, (source, old, new))
            missing_change += int(
                (src_present & old_present).sum() - (src_present & new_present).sum()
            )
            excess_change += int(
                (~src_present & new_present).sum() - (~src_present & old_present).sum()
            )
            for depths, present, direction in ((old, old_present, 1), (new, new_present, -1)):
                shared = src_present & present
                errors = np.abs(source[shared] - depths[shared])
                missed = np.count_nonzero(src_present ^ present)
                gain += direction * float(
                    np.minimum(errors, COMPARISON_CAP_MM).sum() + missed * COMPARISON_CAP_MM
                )
                raw += direction * float(
                    np.minimum(errors, MISSING_RAY_COST_MM).sum() + missed * MISSING_RAY_COST_MM
                )
        gains.append(gain)
        frozen.append(raw)
        missing_changes.append(missing_change)
        excess_changes.append(excess_change)
    return gains, frozen, missing_changes, excess_changes, ray_count


def _inherit_colours(
    index: AssemblyIndex, removed: set[int], proposal: tuple[Placement, ...]
) -> tuple[Placement, ...]:
    result = []
    fallback = COLORS_BY_KEY[DEFAULT_COLOR]
    for part in proposal:
        cells = index.owners[envelope(part)]
        origins = Counter(i for i in cells.ravel().tolist() if i in removed)
        colours = (
            REFINEMENT_COLORS_BY_KEY[index.placements[i].color] for i, _ in origins.most_common()
        )
        colour = next((c for c in colours if verified(part.brick_type, c)), fallback)
        result.append(apply_colour(part, colour))
    return tuple(result)


def _candidate_stock(
    index: AssemblyIndex, cell: Cell, missing: bool, points: np.ndarray, normals: np.ndarray
) -> Iterator[tuple[str, set[int], tuple[Placement, ...]]]:
    x, y, z = cell
    owner = int(index.owners[cell])
    if not missing and owner >= 0 and index.placements[owner].position.z > 0:
        for plates in _trim_stock(index.placements[owner], cell):
            yield "adaptive plates", {owner}, plates
    primaries: list[tuple[str, Placement]] = []
    if missing:
        # Try short stock first, then spans up to four studs. The seeded
        # surface cell can sit away from the supporting stud.
        heights = (0, 1) if z + 2 < index.allowed.shape[2] and index.allowed[x, y, z + 2] else (0,)
        for size, ids in enumerate(BAR_PARTS, 1):
            for height in heights:
                for angle in (0,) if size == 1 else (0, 90):
                    for offset in range(size):
                        origin = (x - offset, y, z) if angle == 0 else (x, y - offset, z)
                        primaries.append(
                            ("exterior support", _placement(ids[height], origin, angle))
                        )
    fitted = [
        ("specialized hull", p) for _, p in specialized_options(cell, missing, points, normals)[:6]
    ]
    primaries = fitted + primaries if not missing else primaries + fitted
    for method, primary in primaries:
        if not _in_grid(primary, index.allowed.shape):
            yield "out of bounds", set(), ()
            continue
        if not inside_protection(primary, index.allowed):
            yield "protected space", set(), ()
            continue
        removed = set(np.unique(index.owners[envelope(primary)]).tolist()) - {-1}
        if len(removed) > MAX_REMOVED_PARTS or any(
            index.placements[i].position.z == 0
            or index.placements[i].brick_type.shape != "rectangular"
            for i in removed
        ):
            yield "retained ground, specialized stock, or neighborhood limit", set(), ()
            continue
        proposal = repack(index, (primary,), removed, plates_first=False) if removed else (primary,)
        if proposal is None:
            yield "local repack limit", set(), ()
            continue
        have_route = False
        for support in supports_for(index, primary):
            yield method, removed, (*proposal, *support)
            have_route = True
        if not have_route and removed:
            # A repacked neighbor can provide the studs vacated by the old part.
            yield method, removed, proposal
        elif not have_route:
            yield "no local attachment route", set(), ()


def refine(
    index: AssemblyIndex,
    masks: RepairMasks,
    seeds: Iterator[tuple[Cell, bool]],
    frames: tuple[dict[str, View], ...],
    samples: Callable[[Cell], tuple[np.ndarray, np.ndarray]],
    cap: int,
    deadline: float,
    checkpoint: Callable[[list[dict[str, object]]], None],
    *,
    option_limit: int = MAX_OPTIONS,
    ray_limit: int = MAX_RAY_TRIALS,
) -> dict[str, object]:
    accepted: list[dict[str, object]] = []
    rejected: Counter[str] = Counter()
    by_part: dict[str, Counter[str]] = {}
    options = scored = visited = cavity_used = observed_recovered = 0
    stop = "seed list exhausted"
    for cell, missing in seeds:
        if visited >= MAX_SEEDS:
            stop = "seed limit"
            break
        if cell[2] == 0 or (missing == (index.owners[cell] >= 0)):
            continue
        visited += 1
        best: Trial | None = None
        seed_scored = 0
        points, normals = samples(cell)
        tried: set[tuple[frozenset[int], tuple[Placement, ...]]] = set()
        for method, removed, stock in _candidate_stock(index, cell, missing, points, normals):
            if monotonic() >= deadline or options >= option_limit or scored >= ray_limit:
                stop = (
                    "stage soft deadline"
                    if monotonic() >= deadline
                    else "option limit"
                    if options >= option_limit
                    else "ray trial limit"
                )
                break
            if seed_scored >= MAX_RAY_TRIALS_PER_SEED:
                break
            options += 1
            if not stock:
                rejected[method] += 1
                continue
            key = (frozenset(removed), stock)
            if key in tried:
                rejected["duplicate proposal"] += 1
                continue
            tried.add(key)
            family = stock[0].brick_type.part_id
            counts = by_part.setdefault(family, Counter())
            proposal = _inherit_colours(index, removed, stock)
            rejection = index.replace(removed, proposal, cap, commit=False)
            if rejection:
                rejected[rejection] += 1
                counts[rejection] += 1
                continue
            previous = tuple(index.placements[i] for i in sorted(removed))
            occupied = _body_material(proposal)
            new = occupied - _body_material(previous)
            lost = _body_material(previous) - occupied
            cavity = sum(bool(masks.hollow[c]) for c in new)
            recovered = sum(bool(masks.shell[c]) for c in new)
            lost_shell = sum(bool(masks.shell[c]) for c in lost)
            observed_gain = sum(bool(masks.observed[c]) for c in new)
            observed_loss = sum(bool(masks.observed[c]) for c in lost)
            if any(masks.reinforcement[c] for c in lost):
                rejection = "would remove planned reinforcement"
            elif (
                cavity > MAX_CAVITY_CELLS_PER_PATCH or cavity_used + cavity > MAX_CAVITY_CELLS_TOTAL
            ):
                rejection = "cavity limit"
            elif lost_shell > MAX_SHELL_CELLS_TRIMMED_PER_PATCH:
                rejection = "shell trim limit"
            elif missing and (cell not in new or recovered <= lost_shell):
                rejection = "does not recover seeded shell"
            elif observed_recovered + observed_gain < observed_loss:
                rejection = "would regress historical observed coverage"
            else:
                rejection = None
            if rejection:
                rejected[rejection] += 1
                counts[rejection] += 1
                continue
            scored += 1
            seed_scored += 1
            gained, frozen, missing_delta, excess_delta, rays = _local_depth(
                index, removed, proposal, frames
            )
            if (
                rays < MIN_CHANGED_RAYS
                or sum(gained) < MIN_GAIN_MM_RAYS
                or min((*gained, *frozen)) < -RAY_TOLERANCE_MM
                or max(missing_delta) > 0
            ):
                rejected["insufficient continuous ray improvement"] += 1
                counts["insufficient continuous ray improvement"] += 1
                continue
            cost = max(1, len(proposal) - len(removed))
            score = (gained[0] + HEAD_WEIGHT * sum(gained[1:])) / cost
            record: dict[str, object] = {
                "method": method,
                "seed": list(cell),
                "primaryPart": family,
                "removed": [pose_record(p) for p in previous],
                "added": [pose_record(p) for p in proposal],
                "cavityCellsConsumed": cavity,
                "recoveredShellCells": recovered,
                "trimmedShellCells": lost_shell,
                "recoveredObservedCells": observed_gain,
                "trimmedObservedCells": observed_loss,
                "regionCappedDepthGainMmRays": gained,
                "regionFrozenDepthGainMmRays": frozen,
                "regionMissingRayChange": missing_delta,
                "regionExcessRayChange": excess_delta,
                "changedRays": rays,
            }
            if best is None or score > best[0]:
                if best is not None:
                    rejected["better gain per added part"] += 1
                    by_part[str(best[3]["primaryPart"])]["better gain per added part"] += 1
                best = score, removed, proposal, record
            else:
                rejected["better gain per added part"] += 1
                counts["better gain per added part"] += 1
        if best:
            _, removed, proposal, record = best
            if index.replace(removed, proposal, cap):
                raise ValueError("Previously validated V8.7 patch failed to apply.")
            cavity_used += int(str(record["cavityCellsConsumed"]))
            observed_recovered += int(str(record["recoveredObservedCells"])) - int(
                str(record["trimmedObservedCells"])
            )
            by_part[str(record["primaryPart"])]["accepted"] += 1
            accepted.append(record)
            checkpoint(accepted)
        if stop != "seed list exhausted":
            break
    return {
        "accepted": accepted,
        "rejectionCounts": dict(rejected),
        "outcomesByPrimaryPart": by_part,
        "generatedOptions": options,
        "rayTrials": scored,
        "visitedSeeds": visited,
        "stopReason": stop,
        "optionLimit": option_limit,
        "rayTrialLimit": ray_limit,
        "seedLimit": MAX_SEEDS,
        "cavityCellLimitPerPatch": MAX_CAVITY_CELLS_PER_PATCH,
        "cavityCellLimitTotal": MAX_CAVITY_CELLS_TOTAL,
        "maxSupportDropPlates": MAX_SUPPORT_DROP_PLATES,
        "maxSupportFrontier": MAX_SUPPORT_FRONTIER,
    }
