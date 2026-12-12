"""Explicit offline iterative adapter; no production converter imports this module."""

import json
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from itertools import chain, islice, product
from sys import getsizeof
from time import monotonic
from typing import Literal

import numpy as np

from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as old
from app.conversion import surface_prioritisation as scheduling
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import (
    CONTRACT,
    Assembly,
    Budgets,
    ColourPermissionError,
    GeometryCache,
    HistoricalProtection,
    Work,
    WorkLimit,
    permissions,
)
from app.conversion.mechanical_connectors import (
    MechanicalInterfaceKind,
    matching_vertical_connectors,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.physical_geometry import MicroCell
from app.conversion.v8_visuals import EDGE_TOLERANCE, Camera, Frame, rasterize
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_refinement import (
    MIN_CHANGED_RAYS,
    MIN_GEOMETRY_RAY_GAIN_MM,
    _loss,
    ray_crop,
)
from app.conversion.v83_surface import View
from app.conversion.v84_reconstruction import (
    MAX_ADDED_PARTS,
    MAX_REMOVED_PARTS,
    RAY_DEPTH_NOISE_MM,
    Cell,
    _rectangular_shapes,
    pose_record,
)
from app.conversion.v87_refinement import _column

DEFAULT_BUDGETS = Budgets()


def measured_raster(mesh: np.ndarray, camera: Camera, work: Work) -> Frame:
    """Count the actual fragment candidates visited by the existing rasterizer.

    This repeats its projection/bounding arithmetic, not its depth decision. The
    count includes pixels later rejected by barycentric or clipping checks.
    """
    projected = (mesh - camera.center) @ camera.basis.T
    if camera.distance is None:
        inverse = np.ones(projected.shape[:2])
        eligible = np.ones(len(mesh), bool)
    else:
        w = camera.distance - projected[..., 2]
        eligible = (w > 0).all(axis=1)
        inverse = camera.distance / np.where(w > 0, w, 1)
    screen = projected[..., :2] * inverse[..., None]
    screen *= (camera.pixels_per_mm, -camera.pixels_per_mm)
    screen += (camera.size - 1) / 2
    low = np.maximum(np.ceil(screen.min(axis=1)), 0).astype(int)
    high = np.minimum(np.floor(screen.max(axis=1)), camera.size - 1).astype(int)
    sides = high - low + 1
    first, second = screen[:, 1] - screen[:, 0], screen[:, 2] - screen[:, 0]
    determinant = first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]
    eligible &= (sides > 0).all(axis=1) & (np.abs(determinant) > EDGE_TOLERANCE)
    if camera.clip_mm is not None:
        eligible &= (mesh.max(axis=1) >= camera.clip_mm[0]).all(axis=1)
        eligible &= (mesh.min(axis=1) <= camera.clip_mm[1]).all(axis=1)
    work.charge("raster triangles", len(mesh))
    work.charge("raster pixels", camera.size**2)
    work.charge("raster work", int(np.prod(sides[eligible], axis=1).sum()))
    return rasterize(mesh, camera)


def depth(triangles: list[np.ndarray], camera: Camera, work: Work) -> np.ndarray:
    return measured_raster(np.concatenate(triangles), camera, work).depth


def repack(
    state: Assembly, primary: BrickPlacement, removed: set[int], colour: str
) -> tuple[BrickPlacement, ...] | None:
    # Same V8.4 envelope retiling and shape order, against current owner records.
    def cells(p: BrickPlacement) -> set[Cell]:
        sx, sy, sz = envelope(p)
        return set(
            product(range(sx.start, sx.stop), range(sy.start, sy.stop), range(sz.start, sz.stop))
        )

    remaining: set[Cell] = set().union(*(cells(state.placements[i]) for i in sorted(removed)))
    remaining.difference_update(cells(primary))
    added = [primary]
    while remaining:
        if len(added) >= MAX_ADDED_PARTS:
            return None
        x, y, z = min(remaining, key=lambda c: (c[2], c[1], c[0]))
        for part, angle, dx, dy, dz in _rectangular_shapes():
            occupied = set(product(range(x, x + dx), range(y, y + dy), range(z, z + dz)))
            if occupied <= remaining:
                added.append(BrickPlacement(part, GridPosition(x, y, z), angle, colour))
                remaining.difference_update(occupied)
                break
        else:
            raise ValueError("Verified 1x1 plate must tile stock remainder.")
    return tuple(added)


def support_retile(
    state: Assembly,
    primary: BrickPlacement,
    removed: set[int],
    repacked: tuple[BrickPlacement, ...],
    nearby: set[int],
    work: Work,
) -> Iterator[tuple[set[int], tuple[BrickPlacement, ...]]]:
    """Try one local rectangular owner with obstructing unmatched top studs.

    Preserve its lower stock in one-stud columns, shortening only obstructing
    columns by one plate. Full transaction validation decides whether the
    resulting contacts, permissions and retained dependencies are acceptable.
    """
    if len(removed) >= MAX_REMOVED_PARTS:
        return
    receivers = tuple(
        c
        for c in mixed.qualification_connectors(primary)
        if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
    )
    bodies = mixed.body_prisms_mm(primary)
    protected_owners: set[int] | None = None
    for owner in sorted(nearby - removed):
        work.charge("owner visits")
        work.charge("alternative owners examined")
        part = state.placements[owner]
        if part.position.z == 0 or part.brick_type.part_id not in old.COUNTERPART_IDS:
            continue
        if state.historical is not None:
            if protected_owners is None:
                protected_owners = set()
                for membership in state.historical.exceptions:
                    work.charge("protection queries")
                    protected_owners.add(membership[0])
            if owner in protected_owners:
                continue
        if removed and not any((removed | {owner}) <= group for group in state.groups):
            continue
        bad: set[tuple[int, int]] = set()
        for stud, box in mixed.stud_clearance_boxes_mm(part):
            work.charge("clearance checks")
            intersects_body = False
            for body in bodies:
                work.charge("SAT calls")
                if q._prisms_overlap(box, body):
                    intersects_body = True
                    break
            if intersects_body and not (
                matching_vertical_connectors((stud,), receivers)
                and mixed.nominal_contact(part, primary)
            ):
                bad.add((int(stud.coordinate[0] - 0.5), int(stud.coordinate[1] - 0.5)))
        if not bad:
            continue
        work.charge("alternative repair attempts")
        sx, sy, sz = envelope(part)
        columns: list[BrickPlacement] = []
        for x, y in product(range(sx.start, sx.stop), range(sy.start, sy.stop)):
            work.charge("alternative column visits")
            work.charge("owner visits")
            top = sz.stop - ((x, y) in bad)
            if top > sz.start:
                columns.extend(_column(x, y, sz.start, top))
            if len(repacked) + len(columns) > MAX_ADDED_PARTS:
                break
        else:
            work.charge("alternative plans generated")
            yield (
                removed | {owner},
                repacked
                + tuple(replace(p, color=part.color, color_id=part.color_id) for p in columns),
            )
        # A single deterministic owner is considered per candidate.
        return


def render(parts: tuple[BrickPlacement, ...], view: View, work: Work) -> Frame:
    mesh = np.concatenate([old.placement_triangles(p) for p in parts])
    return measured_raster(mesh, view.camera, work)


def refresh(
    state: Assembly, frames: tuple[dict[str, View], ...], work: Work
) -> tuple[tuple[dict[str, View], ...], float, tuple[dict[str, np.ndarray], ...]]:
    mesh = np.concatenate([shape.triangles for shape in state.shapes.values()])
    triangle_owners = np.concatenate(
        [np.full(len(state.shapes[i].triangles), i, dtype=np.int64) for i in state.placements]
    )
    refreshed = []
    owners = []
    loss = 0.0
    for region in frames:
        views = {}
        owner_views = {}
        for name, view in region.items():
            frame = measured_raster(mesh, view.camera, work)
            # Source cameras and depth evidence are fixed throughout the run.
            views[name] = replace(view, assembly=frame)
            visible_owners = np.full(frame.face.shape, -1, dtype=np.int64)
            visible_owners[frame.visible] = triangle_owners[frame.face[frame.visible]]
            visible_owners.setflags(write=False)
            owner_views[name] = visible_owners
            mask = frame.visible | view.source.visible
            loss += float(_loss(view.source.depth[mask], frame.depth[mask]).sum())
        refreshed.append(views)
        owners.append(owner_views)
    return tuple(refreshed), loss, tuple(owners)


def patch_gain(
    state: Assembly,
    removed: set[int],
    added: tuple[BrickPlacement, ...],
    frames: tuple[dict[str, View], ...],
    work: Work,
) -> tuple[float, int, list[float]]:
    """Unchanged V8.4 changed-ray objective, with multi-owner slab discovery."""
    before = [state.shapes[i].triangles for i in sorted(removed)]
    after = [old.placement_triangles(p) for p in added]
    mesh = np.concatenate((*before, *after))
    low = np.maximum(0, np.floor(mesh.min(axis=(0, 1)) / q.MM_SCALE).astype(int) - 1)
    high = np.ceil(mesh.max(axis=(0, 1)) / q.MM_SCALE).astype(int) + 1
    # Exact envelope slab predicate from M6A.2, evaluated once per axis instead
    # of once per owner per view. This includes occluded retained geometry.
    owners = tuple(i for i in state.placements if i not in removed)
    sections = np.asarray(
        [[(s.start, s.stop) for s in envelope(state.placements[i])] for i in owners]
    ).reshape(-1, 3, 2)
    contributing: dict[int, list[np.ndarray]] = {}
    for axis in range(3):
        dimensions = [a for a in range(3) if a != axis]
        relevant = (
            (sections[:, dimensions, 0] < high[dimensions])
            & (low[dimensions] < sections[:, dimensions, 1])
        ).all(axis=1)
        contributing[axis] = [
            state.shapes[i].triangles for i, keep in zip(owners, relevant, strict=True) if keep
        ]
    work.charge("ray owner visits", len(owners))
    rays = 0
    regional = []
    for region in frames:
        gain = 0.0
        for view in region.values():
            crop = ray_crop(mesh, view.camera)
            if crop is None:
                continue
            window, camera = crop
            axis = int(np.argmax(np.abs(camera.basis[2])))
            # Discover every retained envelope in the ray slab, including bodies
            # hidden behind removed stock. Do not use only currently visible IDs.
            retained = contributing[axis]

            base = depth(retained, camera, work) if retained else -np.inf
            previous = (
                np.maximum(base, depth(before, camera, work))
                if before
                else np.broadcast_to(base, (camera.size, camera.size))
            )
            following = np.maximum(base, depth(after, camera, work))
            changed = ~np.isclose(previous, following, rtol=0, atol=RAY_DEPTH_NOISE_MM)
            source = view.source.depth[window][changed]
            gain += float(
                (_loss(source, previous[changed]) - _loss(source, following[changed])).sum()
            )
            rays += int(changed.sum())
        regional.append(gain)
    return sum(regional) / max(1, rays), rays, regional


@dataclass(slots=True)
class Result:
    placements: tuple[BrickPlacement, ...]
    state: Assembly | None = None
    evidence: tuple[dict[str, View], ...] = ()
    ray_owners: tuple[dict[str, np.ndarray], ...] = ()
    candidates: list[dict[str, object]] = field(default_factory=list)
    transactions: list[dict[str, object]] = field(default_factory=list)
    stop: str = "regions exhausted"
    work: Counter[str] = field(default_factory=Counter)
    timings: dict[str, float] = field(default_factory=dict)
    nominal_loss: list[float] = field(default_factory=list)

    def record(self) -> dict[str, object]:
        return {
            "stop": self.stop,
            "work": dict(self.work),
            "timings": self.timings,
            "nominalLossSumMmRays": self.nominal_loss,
            "transactions": self.transactions,
            "candidates": self.candidates,
            "finalPlacements": [pose_record(p) for p in self.placements],
        }

    def inspection(self, placement: BrickPlacement) -> dict[str, object]:
        """Explicit detailed geometry export, kept out of candidate search logs."""
        shape = (
            q.body_prisms_mm(placement)
            if placement.brick_type.part_id in old.ALL_WEDGE_EXPERIMENTAL_IDS
            else mixed.body_prisms_mm(placement)
        )
        return {
            **pose_record(placement),
            "bodyPrismsMm": [p.tolist() for p in shape],
            "interfaces": [
                {"coordinate": c.coordinate, "kind": c.interface_kind.value}
                for c in mixed.qualification_connectors(placement)
            ],
        }


@dataclass(frozen=True, slots=True)
class CandidateExperiment:
    """Opt-in pose screening; B1 and B2 share the same finite allowance."""

    support_priority: bool = False
    screening_poses: int = 2268
    reuse_geometry: bool = False
    adaptive: bool = False

    def __post_init__(self) -> None:
        if type(self.screening_poses) is not int or self.screening_poses < 0:
            raise ValueError("screening_poses must be a nonnegative integer")
        if self.adaptive and (self.reuse_geometry or self.support_priority):
            raise ValueError("adaptive scheduling requires the uncached B1 ordering")


def enumerate_screening_poses(
    seed: Cell,
    missing: bool,
    admission: old.Admission,
    colour: str,
    limits: old.Limits,
    work: Work,
) -> tuple[BrickPlacement, ...]:
    """Enumerate the existing deterministic B1 pose domain once."""
    # Original poses retain access; the alternative domain cycles through
    # heights, turns and identities before advancing the horizontal anchor.
    originals = sorted(
        old.candidates_near(seed, missing, admission, colour, limits),
        key=lambda p: (
            p.orientation_degrees,
            old.ALL_WEDGE_EXPERIMENTAL_IDS.index(p.brick_type.part_id),
            p.position.z,
            p.position.x,
            p.position.y,
        ),
    )
    alternatives = (
        BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, colour)
        for x, y, z, angle, key in product(
            range(seed[0] - 1, seed[0] + 2),
            range(seed[1] - 1, seed[1] + 2),
            range(seed[2] - 3, seed[2] + 4),
            q.QUARTER_TURNS[: limits.orientations],
            old.ALL_WEDGE_EXPERIMENTAL_IDS,
        )
        if key in admission.part_ids
    )
    ordered_alternatives = sorted(
        alternatives,
        key=lambda p: (
            p.position.x,
            p.position.y,
            p.position.z - seed[2],
            p.orientation_degrees,
            old.ALL_WEDGE_EXPERIMENTAL_IDS.index(p.brick_type.part_id),
        ),
    )
    work.charge("screening original enumerated", len(originals))
    work.charge("screening alternative enumerated", len(ordered_alternatives))
    poses: dict[BrickPlacement, None] = {}
    for pose in (*originals, *ordered_alternatives):
        if pose in poses:
            work.charge("screening duplicate poses")
        else:
            poses[pose] = None
    return tuple(poses)


def screened_candidates(
    state: Assembly,
    seed: Cell,
    missing: bool,
    admission: old.Admission,
    colour: str,
    limits: old.Limits,
    experiment: CandidateExperiment,
    work: Work,
    *,
    region_id: int = 0,
    region_count: int = 1,
    geometry_cache: GeometryCache | None = None,
    pose_batch: tuple[BrickPlacement, ...] | None = None,
    regional_geometry_calls: list[int] | None = None,
    scheduling_mode: Literal["balanced", "surface"] | None = None,
    source_views: dict[str, View] | None = None,
) -> list[BrickPlacement]:
    """Screen this region's cumulative share before complete replacement planning."""
    if region_count < 1 or not 0 <= region_id < region_count:
        raise ValueError("invalid screening region")
    region_allowance = experiment.screening_poses // region_count + (
        region_id < experiment.screening_poses % region_count
    )
    region_counter = f"screening poses region {region_id}"
    poses = (
        enumerate_screening_poses(seed, missing, admission, colour, limits, work)
        if pose_batch is None
        else pose_batch
    )
    if scheduling_mode is not None:
        if pose_batch is not None or source_views is None:
            raise ValueError("New scheduling modes require non-adaptive source views")
        poses = tuple(scheduling.ordered_poses(poses, scheduling_mode, source_views, work))
    cache = geometry_cache if geometry_cache is not None else GeometryCache()
    region_geometry_count = 0
    admitted: list[tuple[tuple[int, int], int, BrickPlacement]] = []
    for index, p in enumerate(poses):
        exhausted = work.counts[region_counter] >= region_allowance
        if pose_batch is not None:
            exhausted = work.counts["screening poses"] >= experiment.screening_poses
        if exhausted:
            work.charge("screening truncations")
            work.charge("screening uninspected poses", len(poses) - index)
            work.charge(f"screening truncated region {region_id}")
            break
        work.charge("screening poses")
        work.charge(region_counter)
        if scheduling_mode is not None:
            work.counts[f"m10 inspected v{state.version} r{region_id} {p.brick_type.part_id}"] += 1
        if any(
            section.start < 0 or section.stop > size
            for section, size in zip(envelope(p), state.allowed.shape, strict=True)
        ):
            continue
        work.charge("screening bounds passes")
        if regional_geometry_calls is not None:
            if regional_geometry_calls[region_id] >= work.limits.geometry_entries:
                raise WorkLimit("geometry cache limit")
            regional_geometry_calls[region_id] += 1
        if geometry_cache is not None:
            # The original per-call cache would fail at this same point even
            # when an earlier assembly version already computed the geometry.
            if region_geometry_count >= work.limits.geometry_entries:
                raise WorkLimit("geometry cache limit")
            region_geometry_count += 1
            # GeometryCache validates the placement and keys by contract and full pose.
            # Eviction keeps reuse bounded without changing the logical pose budget.
            key = (CONTRACT, p)
            if key in cache.entries:
                work.charge("screening cache hits")
                work.charge("screening static computations avoided")
            else:
                work.charge("screening cache misses")
                if len(cache.entries) >= work.limits.geometry_entries and cache.entries:
                    del cache.entries[next(iter(cache.entries))]
                    cache.local.clear()
                    work.charge("screening cache evictions")
                work.charge("screening static computations")
        shape = cache.get(p, work)
        work.charge("screening geometry builds")
        # Count permission volume separately; the existing protection and
        # validation counters still enforce their original limits.
        work.charge("screening coverage cells", len(shape.coverage))
        if geometry_cache is not None:
            work.charge("screening state-dependent permission checks")
        try:
            permissions(p, shape, state.allowed, state.protected, work, historical=state.historical)
        except ValueError as error:
            reason = str(error)
            if reason != "manufactured colour":
                work.charge("screening colour passes")
            if reason not in ("manufactured colour", "material permission"):
                work.charge("screening material passes")
            work.charge(f"screening rejected: {reason}")
            continue
        work.charge("screening colour passes")
        work.charge("screening material passes")
        work.charge("screening permission passes")
        if scheduling_mode is not None:
            work.counts[f"m10 permitted v{state.version} r{region_id} {p.brick_type.part_id}"] += 1
        priority = (0, 0)
        if experiment.support_priority:
            removed = state.removed_by(p, work)
            direct = False
            drop = False
            # An owner can have been grounded only through a removed owner.
            # Recompute retained grounding from the current directed contacts.
            retained_grounded = {
                owner
                for owner, placement in state.placements.items()
                if owner not in removed and placement.position.z == 0
            }
            for lower_owner, upper_owner in sorted(
                state.edges, key=lambda edge: (state.placements[edge[1]].position.z, edge)
            ):
                work.charge("graph visits")
                if lower_owner in retained_grounded and upper_owner not in removed:
                    retained_grounded.add(upper_owner)
            low = tuple(
                max(0.0, v - limits.support_drop * unit)
                for v, unit in zip(
                    np.asarray((p.position.x, p.position.y, p.position.z)) * q.MM_SCALE,
                    q.MM_SCALE,
                    strict=True,
                )
            )
            high = tuple(s.stop * unit for s, unit in zip(envelope(p), q.MM_SCALE, strict=True))
            for owner in state.spatial.query((low, high), work):
                lower = state.shapes[owner]
                if owner in removed or owner not in retained_grounded:
                    continue
                for stud, _ in lower.studs:
                    work.charge("graph visits")
                    if (
                        state.placements[owner].brick_type.part_id not in mixed.SPECIALISED_IDS
                        and matching_vertical_connectors((stud,), shape.receivers)
                    ):
                        direct = True
                    for receiver in shape.receivers:
                        work.charge("graph visits")
                        distance = receiver.coordinate[2] - stud.coordinate[2]
                        if (
                            0 < distance <= limits.support_drop
                            and matching_vertical_connectors(
                                (stud,), (replace(receiver, coordinate=stud.coordinate),)
                            )
                            and stud.coordinate[:2] == receiver.coordinate[:2]
                        ):
                            drop = True
            priority = (0 if direct else 1, 0 if drop else 1)
        admitted.append((priority, index, p))
    admitted.sort(key=lambda entry: (entry[0], entry[1]))
    eligible = [p for _, _, p in admitted]
    if scheduling_mode is None:
        return eligible
    groups: dict[str, list[BrickPlacement]] = {}
    for placement in eligible:
        groups.setdefault(placement.brick_type.part_id, []).append(placement)
    return scheduling.interleave(groups)


def adaptive_batches(
    state: Assembly,
    regions: tuple[tuple[Cell, bool], ...],
    domains: list[tuple[BrickPlacement, ...]],
    cursors: list[int],
    carried: list[list[BrickPlacement]],
    admission: old.Admission,
    colour: str,
    limits: old.Limits,
    experiment: CandidateExperiment,
    work: Work,
    inspected: set[BrickPlacement],
    previously_pending: set[BrickPlacement],
) -> Iterator[tuple[int, Cell, bool, list[BrickPlacement]]]:
    """Screen fair bounded rounds; discard all permission evidence on a new version."""
    count = len(regions)
    if not count:
        return
    # Reserve two thirds of the initial allowance until the first fair round
    # completes. If there is no transaction, unused capacity is released.
    remaining = experiment.screening_poses - work.counts["screening poses"]
    batch_size = max(1, min(experiment.screening_poses // (3 * count), remaining // count))
    sequences: list[list[BrickPlacement]] = []
    previously_pending.clear()
    previously_pending.update(pose for queue in carried for pose in queue)
    for region_id, domain in enumerate(domains):
        offset = cursors[region_id]
        sequences.append(
            list(dict.fromkeys((*carried[region_id], *domain[offset:], *domain[:offset])))
        )
        carried[region_id] = []
    positions = [0] * count
    planned = [0] * count
    regional_geometry_calls = [0] * count
    pending: list[list[BrickPlacement]] = [[] for _ in regions]
    round_number = 0
    while work.counts["screening poses"] < experiment.screening_poses:
        progress = False
        # Screen all active regions before planning any of this round.
        for region_id, (seed, missing) in enumerate(regions):
            if planned[region_id] >= limits.candidates_per_region:
                continue
            sequence = sequences[region_id]
            begin = positions[region_id]
            available = experiment.screening_poses - work.counts["screening poses"]
            batch = tuple(sequence[begin : begin + min(batch_size, available)])
            if not batch:
                continue
            positions[region_id] += len(batch)
            progress = True
            if round_number == 0:
                work.counts[f"adaptive version {state.version} region {region_id} initial"] = len(
                    batch
                )
            for pose in batch:
                if pose in inspected:
                    work.charge("adaptive repeated inspections")
                else:
                    inspected.add(pose)
                    work.charge("adaptive unique poses")
            if round_number:
                work.charge("adaptive redistributed inspections", len(batch))
            domain = domains[region_id]
            if domain:
                cursors[region_id] = (domain.index(batch[-1]) + 1) % len(domain)
            pending[region_id].extend(
                screened_candidates(
                    state,
                    seed,
                    missing,
                    admission,
                    colour,
                    limits,
                    experiment,
                    work,
                    region_id=region_id,
                    region_count=count,
                    pose_batch=batch,
                    regional_geometry_calls=regional_geometry_calls,
                )
            )
            work.charge(f"adaptive batches region {region_id}")
        ready: list[list[BrickPlacement]] = []
        for region_id in range(count):
            room = limits.candidates_per_region - planned[region_id]
            options = pending[region_id][:room]
            del pending[region_id][:room]
            planned[region_id] += len(options)
            # Pending entries carry only pose identity, never permission evidence.
            carried[region_id] = options + pending[region_id]
            ready.append(options)
        work.counts["adaptive maximum queued poses"] = max(
            work.counts["adaptive maximum queued poses"], sum(map(len, carried))
        )
        if round_number == 0:
            work.counts[f"adaptive version {state.version} reserved inspections"] = (
                experiment.screening_poses - work.counts["screening poses"]
            )
        for region_id, (seed, missing) in enumerate(regions):
            options = ready[region_id]
            if options:
                carried[region_id] = pending[region_id].copy()
                yield region_id, seed, missing, options
        if not progress:
            break
        round_number += 1
    if work.counts["screening poses"] < experiment.screening_poses and any(
        planned[i] >= limits.candidates_per_region
        and (pending[i] or positions[i] < len(sequences[i]))
        for i in range(count)
    ):
        work.charge("adaptive planning truncations")


def reconstruct(
    parts: tuple[BrickPlacement, ...],
    allowed: np.ndarray,
    regions: tuple[tuple[Cell, bool], ...],
    evidence: tuple[dict[str, View], ...],
    cap: int,
    *,
    admission: old.Admission = old.DISABLED,
    protected: frozenset[MicroCell] = frozenset(),
    historical: HistoricalProtection | None = None,
    colour: str = "black",
    candidate_limits: old.Limits = old.DEFAULT_LIMITS,
    budgets: Budgets = DEFAULT_BUDGETS,
    single_transaction: bool = False,
    before_commit: Callable[[Assembly], None] | None = None,
    candidate_experiment: CandidateExperiment | None = None,
    scheduling_mode: Literal["balanced", "surface"] | None = None,
    support_aware: bool = False,
) -> Result:
    """Return only the last independently accepted snapshot, including on limits.

    before_commit is a failure-injection seam. Unknown failures propagate; no
    mutation of any prior snapshot occurs even if it raises after final audit.
    """
    result = Result(parts)
    if scheduling_mode is not None and (
        candidate_experiment is None
        or candidate_experiment.support_priority
        or candidate_experiment.reuse_geometry
        or candidate_experiment.adaptive
    ):
        raise ValueError("New scheduling requires the uncached B1 experiment")
    if not admission.part_ids:
        result.stop = "admission disabled"
        return result
    work = Work(budgets)
    screening_cache = (
        GeometryCache() if candidate_experiment and candidate_experiment.reuse_geometry else None
    )
    result.work = work.counts
    carried: list[list[BrickPlacement]] = []
    started = monotonic()
    try:
        if (
            sum(v.source.depth.size for region in evidence for v in region.values())
            > budgets.raster_pixels
        ):
            raise WorkLimit("input raster limit")
        state = Assembly.build(parts, allowed, protected, cap, work, historical=historical)
        frames, loss, ray_owners = refresh(state, evidence, work)
        result.timings["baseline validation and initial rays"] = monotonic() - started
        result.state, result.evidence, result.ray_owners = state, frames, ray_owners
        result.nominal_loss.append(loss)
        fingerprints = {frozenset(state.placements.values())}
        transaction_limit = (
            min(1, budgets.transactions) if single_transaction else budgets.transactions
        )
        active_regions = regions[: candidate_limits.regions]
        domains: list[tuple[BrickPlacement, ...]] = []
        cursors = [0] * len(active_regions)
        carried = [[] for _ in active_regions]
        inspected: set[BrickPlacement] = set()
        previously_pending: set[BrickPlacement] = set()
        if candidate_experiment and candidate_experiment.adaptive:
            domains = [
                enumerate_screening_poses(seed, missing, admission, colour, candidate_limits, work)
                for seed, missing in active_regions
            ]
        while len(result.transactions) < transaction_limit:
            accepted = False
            seen: set[BrickPlacement] = set()
            # Restart from fixed seeds on each new version. Candidate owners,
            # support plans and source-ray state are recomputed from that version.
            steps: Iterator[tuple[int, Cell, bool, list[BrickPlacement] | None]]
            if candidate_experiment and candidate_experiment.adaptive:
                steps = iter(
                    adaptive_batches(
                        state,
                        active_regions,
                        domains,
                        cursors,
                        carried,
                        admission,
                        colour,
                        candidate_limits,
                        candidate_experiment,
                        work,
                        inspected,
                        previously_pending,
                    )
                )
            else:
                steps = (
                    (region_id, seed, missing, None)
                    for region_id, (seed, missing) in enumerate(active_regions)
                )
            for region_id, seed, missing, adaptive_options in steps:
                best: (
                    tuple[float, Assembly, dict[str, object], set[int], tuple[BrickPlacement, ...]]
                    | None
                ) = None
                options: Iterator[BrickPlacement]
                if adaptive_options is not None:
                    options = iter(p for p in adaptive_options if p not in seen)
                elif candidate_experiment is None:
                    options = old.candidates_near(
                        seed, missing, admission, colour, candidate_limits
                    )
                else:
                    screened = screened_candidates(
                        state,
                        seed,
                        missing,
                        admission,
                        colour,
                        candidate_limits,
                        candidate_experiment,
                        work,
                        region_id=region_id,
                        region_count=min(len(regions), candidate_limits.regions),
                        geometry_cache=screening_cache,
                        scheduling_mode=scheduling_mode,
                        source_views=frames[region_id] if scheduling_mode is not None else None,
                    )
                    if len(screened) > candidate_limits.candidates_per_region:
                        work.charge("screening planning truncations")
                        work.charge(
                            "screening planning omitted",
                            len(screened) - candidate_limits.candidates_per_region,
                        )
                    options = iter(screened)
                for p in islice(options, candidate_limits.candidates_per_region):
                    if work.counts["candidates"] >= budgets.candidates:
                        raise WorkLimit("candidate limit")
                    work.charge("candidates")
                    if scheduling_mode is not None:
                        work.counts[
                            f"m10 planned v{state.version} r{region_id} {p.brick_type.part_id}"
                        ] += 1
                    if adaptive_options is not None:
                        work.charge(f"adaptive planned region {region_id} version {state.version}")
                        if p in previously_pending:
                            work.charge("adaptive previously pending planned")
                    summary: dict[str, object] = {
                        **pose_record(p),
                        "version": state.version,
                        "region": region_id,
                        "failure": None,
                    }
                    result.candidates.append(summary)
                    if len(json.dumps(result.candidates)) > budgets.diagnostic_bytes:
                        result.candidates.pop()
                        raise WorkLimit("diagnostic byte limit")
                    try:
                        if p in seen:
                            raise ValueError("duplicate")
                        seen.add(p)
                        if any(
                            s.start < 0 or s.stop > n
                            for s, n in zip(envelope(p), allowed.shape, strict=True)
                        ):
                            raise ValueError("bounds")
                        removed = state.removed_by(p, work)
                        summary["removedOwners"] = sorted(removed)
                        if len(removed) > MAX_REMOVED_PARTS or any(
                            state.placements[i].position.z == 0 for i in removed
                        ):
                            raise ValueError("foundation or removal limit")
                        if removed and not any(removed <= group for group in state.groups):
                            raise ValueError("disconnected removed owners")
                        if any(
                            state.placements[i].brick_type.part_id
                            in mixed.COMPATIBLE_HISTORICAL_IDS
                            and not all(
                                a.start <= b.start and b.stop <= a.stop
                                for a, b in zip(
                                    envelope(p), envelope(state.placements[i]), strict=True
                                )
                            )
                            for i in removed
                        ):
                            raise ValueError("partial historical owner removal")
                        if any(
                            state.placements[i].brick_type.part_id in mixed.CURVED_IDS
                            for i in removed
                        ):
                            raise ValueError("curved historical owner removal unreviewed")
                        repacked = repack(state, p, removed, colour)
                        if repacked is None:
                            raise ValueError("repack limit")
                        # Existing support-plan order; restrict retained discovery
                        # to the primary/column neighbourhood before transforming.
                        low = tuple(
                            max(0.0, v - candidate_limits.support_drop * unit)
                            for v, unit in zip(
                                np.asarray((p.position.x, p.position.y, p.position.z)) * q.MM_SCALE,
                                q.MM_SCALE,
                                strict=True,
                            )
                        )
                        high = tuple(
                            s.stop * unit for s, unit in zip(envelope(p), q.MM_SCALE, strict=True)
                        )
                        nearby = state.spatial.query((low, high), work)
                        retained = tuple(state.placements[i] for i in nearby if i not in removed)
                        plans = old.support_plans(
                            p, retained + repacked[1:], candidate_limits, mixed_stock=True
                        )
                        original_plans = ((removed, repacked, support, False) for support in plans)
                        planned: Iterator[
                            tuple[
                                set[int],
                                tuple[BrickPlacement, ...],
                                tuple[BrickPlacement, ...],
                                bool,
                            ]
                        ]
                        if support_aware and candidate_limits.support_plans:
                            alternatives = (
                                (alternative_removed, alternative_added, (), True)
                                for alternative_removed, alternative_added in support_retile(
                                    state, p, removed, repacked, set(nearby), work
                                )
                            )
                            # Alternatives share the original per-candidate allowance.
                            planned = chain(islice(original_plans, 1), alternatives, original_plans)
                        else:
                            planned = original_plans
                        failure = "support unreachable"
                        summary["trialFailures"] = []
                        for trial_removed, trial_repacked, support, alternative in islice(
                            planned, candidate_limits.support_plans
                        ):
                            if work.counts["trials"] >= budgets.trials:
                                raise WorkLimit("trial limit")
                            work.charge("trials")
                            if support_aware:
                                work.charge(
                                    "alternative trials"
                                    if alternative
                                    else "original support trials"
                                )
                            added = trial_repacked + tuple(
                                replace(s, color=colour) for s in support
                            )
                            try:
                                if alternative and len(added) > MAX_ADDED_PARTS:
                                    raise ValueError("addition limit")
                                trial = state.propose(
                                    trial_removed, added, cap, work, independent=False
                                )
                            except ValueError as error:
                                failure = str(error)
                                trial_failure: dict[str, object] = {"reason": failure}
                                if isinstance(error, ColourPermissionError):
                                    rejected = error.placement
                                    trial_failure["placement"] = {
                                        **pose_record(rejected),
                                        "colorId": rejected.color_id,
                                        "role": "primary"
                                        if rejected == p
                                        else ("retiling" if rejected in repacked else "support"),
                                    }
                                failures = summary["trialFailures"]
                                assert isinstance(failures, list)
                                failures.append(trial_failure)
                                continue
                            eligible = summary.get("mechanicallyEligibleTrials", 0)
                            assert isinstance(eligible, int)
                            summary["mechanicallyEligibleTrials"] = eligible + 1
                            if alternative:
                                work.charge("alternative feasible repairs")
                            fingerprint = frozenset(trial.placements.values())
                            if fingerprint in fingerprints:
                                failure = "cycle or duplicate transaction"
                                break
                            mean, rays, regional = patch_gain(
                                state, trial_removed, added, frames, work
                            )
                            work.charge("scored candidates")
                            summary.update(
                                {
                                    "meanGainMm": mean,
                                    "changedRays": rays,
                                    "retilingCount": len(trial_repacked) - 1,
                                }
                            )
                            if (
                                rays < MIN_CHANGED_RAYS
                                or mean < MIN_GEOMETRY_RAY_GAIN_MM
                                or not regional
                                or min(regional) < -RAY_DEPTH_NOISE_MM
                            ):
                                failure = "existing selection policy"
                                break
                            if best is None or sum(regional) > best[0]:
                                if best:
                                    best[2]["failure"] = "better local arrangement"
                                best = sum(regional), trial, summary, trial_removed, added
                                failure = "pending selection"
                            else:
                                failure = "better local arrangement"
                            break
                        summary["failure"] = failure
                    except ValueError as error:
                        summary["failure"] = str(error)
                if best:
                    _, prospective, selected, removed, added = best
                    audit_started = monotonic()
                    try:
                        prospective.audit(cap, work)
                    except ValueError as error:
                        selected["failure"] = f"independent validation: {error}"
                        work.charge("independent rejections")
                        continue
                    result.timings["independent validation"] = (
                        result.timings.get("independent validation", 0.0)
                        + monotonic()
                        - audit_started
                    )
                    fresh_frames, fresh_loss, fresh_owners = refresh(prospective, frames, work)
                    if fresh_loss > loss + RAY_DEPTH_NOISE_MM:
                        selected["failure"] = "global fidelity regression"
                        continue
                    if before_commit:
                        before_commit(prospective)
                    transaction = {
                        "version": prospective.version,
                        "region": region_id,
                        "seed": seed,
                        "removedOwners": sorted(removed),
                        "retainedOwners": sorted(set(state.placements) - removed),
                        "removedPlacements": [
                            pose_record(state.placements[i]) for i in sorted(removed)
                        ],
                        "addedOwners": list(range(state.next_id, prospective.next_id)),
                        "addedPlacements": [pose_record(p) for p in added],
                        "retilingCount": selected["retilingCount"],
                        "meanGainMm": selected["meanGainMm"],
                        "changedRays": selected["changedRays"],
                        "independentAudit": "passed",
                        "retiredExceptions": sorted(
                            state.historical.exceptions - prospective.historical.exceptions
                        )
                        if state.historical and prospective.historical
                        else [],
                        "removedEdges": sorted(state.edges - prospective.edges),
                        "addedEdges": sorted(prospective.edges - state.edges),
                        "globalNominalLossSumMmRays": fresh_loss,
                    }
                    # One publication point: all indexes, ID allocation, caches,
                    # permissions, graph, lineage and rays advance together.
                    state, frames, loss, ray_owners = (
                        prospective,
                        fresh_frames,
                        fresh_loss,
                        fresh_owners,
                    )
                    result.state, result.evidence, result.ray_owners = state, frames, ray_owners
                    result.placements = tuple(state.placements.values())
                    result.transactions.append(transaction)
                    result.nominal_loss.append(loss)
                    fingerprints.add(frozenset(result.placements))
                    selected["failure"] = None
                    selected["selected"] = True
                    accepted = True
                    break
            if not accepted:
                if candidate_experiment is not None:
                    if (
                        candidate_experiment.adaptive
                        and work.counts["screening poses"] >= candidate_experiment.screening_poses
                    ) or work.counts["screening truncations"]:
                        result.stop = "screening limit"
                    elif (
                        (candidate_experiment.adaptive and any(carried))
                        or work.counts["screening planning truncations"]
                        or work.counts["adaptive planning truncations"]
                    ):
                        result.stop = "per-region candidate limit"
                break
        if len(result.transactions) == transaction_limit:
            result.stop = (
                "single transaction accepted"
                if single_transaction and result.transactions
                else "transaction limit"
            )
    except WorkLimit as error:
        result.stop = str(error)
    result.timings["total"] = monotonic() - started
    if candidate_experiment and candidate_experiment.adaptive:
        result.work["adaptive remaining queued poses"] = sum(map(len, carried))
    if screening_cache is not None:
        result.work["screening cache entries"] = len(screening_cache.entries)
        result.work["screening cache local entries"] = len(screening_cache.local)
        # Shallow container sizes plus array buffers, excluding cell objects;
        # some shared objects may be counted twice. This is not peak memory.
        result.work["screening cache estimated bytes partial"] = sum(
            getsizeof(shape.coverage)
            + getsizeof(shape.positive_volume)
            + sum(array.nbytes for array in shape.bodies)
            + sum(box.nbytes for _, box in shape.studs)
            + shape.triangles.nbytes
            for shape in (*screening_cache.entries.values(), *screening_cache.local.values())
        )
    return result
