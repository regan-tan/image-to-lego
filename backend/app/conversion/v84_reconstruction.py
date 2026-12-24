"""Bounded V8.4 patch reconstruction over the saved V8 assembly."""

from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import cache
from time import monotonic

import numpy as np

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import LegoPart
from app.conversion.v8_outputs import placement_triangles_mm
from app.conversion.v8_visuals import rasterize
from app.conversion.v83_mechanics import (
    LEGAL_ROTATIONS,
    AssemblyIndex,
    body_triangles,
    eligible_parts,
    envelope,
    inside_protection,
)
from app.conversion.v83_refinement import (
    MIN_CHANGED_RAYS,
    MIN_GEOMETRY_RAY_GAIN_MM,
    _loss,
    ray_crop,
)
from app.conversion.v83_surface import SurfaceEvidence, View

MAX_REMOVED_PARTS = 6
MAX_ADDED_PARTS = 18
MAX_NEIGHBORHOODS = 440
MAX_CANDIDATES_PER_NEIGHBORHOOD = 64
DEFAULT_RECONSTRUCTION_ATTEMPTS = 8_000
MAX_ACCEPTED_PATCHES = 180
RAY_DEPTH_NOISE_MM = 1e-6
MIN_HOTSPOT_EXCESS_MM = 0.5
SURFACE_CELL_INSET_MM = 1e-5

Cell = tuple[int, int, int]
Placement = core.BrickPlacement


@dataclass(slots=True)
class ReconstructionReport:
    limit: int
    neighborhoods: int = 0
    attempts: int = 0
    scored: int = 0
    accepted: list[dict[str, object]] = field(default_factory=list)
    rejected: Counter[str] = field(default_factory=Counter)
    trials_by_part: dict[str, Counter[str]] = field(default_factory=dict)
    stop_reason: str = "neighborhood list exhausted"

    def trial(self, part_id: str, outcome: str) -> None:
        self.trials_by_part.setdefault(part_id, Counter())[outcome] += 1
        if outcome != "accepted":
            self.rejected[outcome] += 1

    def record(self) -> dict[str, object]:
        return {
            "attemptLimit": self.limit,
            "attempts": self.attempts,
            "scored": self.scored,
            "neighborhoods": self.neighborhoods,
            "maxNeighborhoods": MAX_NEIGHBORHOODS,
            "maxCandidatesPerNeighborhood": MAX_CANDIDATES_PER_NEIGHBORHOOD,
            "maxRemovedParts": MAX_REMOVED_PARTS,
            "maxAddedParts": MAX_ADDED_PARTS,
            "maxAcceptedPatches": MAX_ACCEPTED_PATCHES,
            "stopReason": self.stop_reason,
            "accepted": self.accepted,
            "rejectionCounts": dict(self.rejected),
            "trialsByPrimaryPart": {
                part_id: dict(counts) for part_id, counts in self.trials_by_part.items()
            },
        }


def pose_record(placement: Placement) -> dict[str, object]:
    p = placement.position
    return {
        "partId": placement.brick_type.part_id,
        "position": [p.x, p.y, p.z],
        "rotation": placement.orientation_degrees,
        "colour": placement.color,
    }


def _triangles(placement: Placement) -> np.ndarray:
    return placement_triangles_mm(placement, body_triangles(placement.brick_type.part_id))


def _patch_cells(placement: Placement) -> set[Cell]:
    x, y, z = envelope(placement)
    return {
        (i, j, k)
        for i in range(x.start, x.stop)
        for j in range(y.start, y.stop)
        for k in range(z.start, z.stop)
    }


@cache
def _rectangular_shapes() -> tuple[tuple[LegoPart, int, int, int, int], ...]:
    shapes = [
        (p, rotation, dx, dy, p.height_plates)
        for p in structural_parts()
        for rotation, dx, dy in (
            ((0, p.length_studs, p.width_studs),)
            if p.length_studs == p.width_studs
            else ((0, p.length_studs, p.width_studs), (90, p.width_studs, p.length_studs))
        )
    ]
    return tuple(sorted(shapes, key=lambda s: (-(s[2] * s[3] * s[4]), s[0].part_id, s[1])))


def repack(
    index: AssemblyIndex,
    primary: tuple[Placement, ...],
    removed: set[int],
    *,
    plates_first: bool,
    trim_curve_roof: bool = False,
) -> tuple[Placement, ...] | None:
    """Retile cut stock outside the primary parts' reserved footprints."""
    remaining = set().union(*(_patch_cells(index.placements[i]) for i in sorted(removed)))
    for placement in primary:
        remaining.difference_update(_patch_cells(placement))
        if trim_curve_roof and placement.brick_type.shape.startswith("curved_slope"):
            long, wide, high = envelope(placement)
            remaining.difference_update(
                (x, y, high.stop)
                for x in range(long.start, long.stop)
                for y in range(wide.start, wide.stop)
            )
    added = list(primary)
    shapes = _rectangular_shapes()
    if plates_first:
        shapes = tuple(sorted(shapes, key=lambda shape: shape[4]))
    while remaining:
        if len(added) >= MAX_ADDED_PARTS:
            return None
        x, y, z = min(remaining, key=lambda c: (c[2], c[1], c[0]))
        for part, angle, dx, dy, dz in shapes:
            if (x + dx - 1, y + dy - 1, z + dz - 1) not in remaining:
                continue
            cells = {
                (i, j, k)
                for i in range(x, x + dx)
                for j in range(y, y + dy)
                for k in range(z, z + dz)
            }
            if cells <= remaining:
                added.append(Placement(part, core.GridPosition(x, y, z), angle))
                remaining.difference_update(cells)
                break
        else:
            raise ValueError("Verified 1x1 plate must tile a rectangular stock remainder.")
    return tuple(added)


def _ray_points(depth: np.ndarray, ys: np.ndarray, xs: np.ndarray, view: View) -> np.ndarray:
    camera = view.camera
    xy = np.column_stack((xs, ys)) - (camera.size - 1) / 2
    xy *= (1 / camera.pixels_per_mm, -1 / camera.pixels_per_mm)
    return np.asarray(camera.center + xy @ camera.basis[:2] + depth[ys, xs, None] * camera.basis[2])


def ranked_neighborhoods(
    index: AssemblyIndex, observed: np.ndarray, full: SurfaceEvidence, roi: SurfaceEvidence | None
) -> Iterator[tuple[Cell, bool]]:
    """Alternate observed missing cells and protrusions in fixed camera frames."""
    missing_mask = observed & index.allowed & (index.owners < 0)
    gap_scores: Counter[Cell] = Counter()
    excess_scores: dict[Cell, float] = {}
    for evidence, weight in ((full, 1), (roi, 3)):
        if evidence is None:
            continue
        for view in evidence.views.values():
            source, assembly = view.source, view.assembly
            comparison = source.visible & assembly.visible
            diff = np.zeros_like(assembly.depth)
            np.subtract(assembly.depth, source.depth, out=diff, where=comparison)
            for mask, frame, gaps in (
                (
                    source.visible & (~assembly.visible | (diff < -MIN_HOTSPOT_EXCESS_MM)),
                    source,
                    True,
                ),
                (
                    assembly.visible & (~source.visible | (diff > MIN_HOTSPOT_EXCESS_MM)),
                    assembly,
                    False,
                ),
            ):
                ys, xs = np.nonzero(mask)
                points = _ray_points(frame.depth, ys, xs, view)
                # Cross grid-plane ties into the body along the camera ray.
                points -= SURFACE_CELL_INSET_MM * view.camera.basis[2]
                cells = np.floor(points / CELL_MM).astype(int)
                valid = ((cells >= 0) & (cells < index.allowed.shape)).all(axis=1) & (
                    cells[:, 2] > 0
                )
                cells, ys, xs = cells[valid], ys[valid], xs[valid]
                if gaps:
                    visible_missing = cells[missing_mask[tuple(cells.T)]]
                    unique, counts = np.unique(visible_missing, axis=0, return_counts=True)
                    for cell, count in zip(unique.tolist(), counts.tolist(), strict=True):
                        x, y, z = cell
                        gap_scores[(x, y, z)] += weight * count
                else:
                    losses = _loss(source.depth[ys, xs], assembly.depth[ys, xs])
                    # Prefer consistently exposed error rather than one high-error pixel.
                    for (x, y, z), loss in zip(cells.tolist(), losses.tolist(), strict=True):
                        key = (x, y, z)
                        excess_scores[key] = max(excess_scores.get(key, 0), weight * loss)
    gap_order = sorted(gap_scores, key=lambda c: (-gap_scores[c], c))
    excess_order = sorted(excess_scores, key=lambda c: (-excess_scores[c], c))
    for i in range(max(len(gap_order), len(excess_order))):
        if i < len(gap_order):
            yield gap_order[i], True
        if i < len(excess_order):
            yield excess_order[i], False


def primary_options(cell: Cell, missing: bool) -> Iterator[tuple[Placement, ...]]:
    """Generate the stock patterns around one high-error cell."""
    x, y, z = cell
    catalogue = eligible_parts(expanded=True)
    if missing:
        # Straight overhangs and two-layer stair-step bonds. The mechanical
        # trial checks actual surviving connections, including below each strut.
        plate = catalogue["3023"]
        for axis, direction in ((0, -1), (1, -1), (0, 1), (1, 1)):
            dx, dy = (direction, 0) if axis == 0 else (0, direction)
            bridge = Placement(
                plate, core.GridPosition(min(x, x + dx), min(y, y + dy), z), axis * 90
            )
            yield (bridge,)
            for sx, sy in ((dx, dy), (dy, dx), (-dy, -dx)):
                strut = Placement(
                    plate,
                    core.GridPosition(min(x + dx, x + dx + sx), min(y + dy, y + dy + sy), z - 1),
                    0 if sx else 90,
                )
                if z > 1:
                    yield bridge, strut
        yield (Placement(catalogue["3024"], core.GridPosition(x, y, z), 0),)

    for part in catalogue.values():
        if part.shape == "rectangular":
            continue
        for angle in LEGAL_ROTATIONS:
            length, width = part.length_studs, part.width_studs
            if angle % 180:
                length, width = width, length
            for i in range(length):
                for j in range(width):
                    bottom = z - (0 if missing else part.height_plates - 1)
                    if bottom > 0:
                        yield (Placement(part, core.GridPosition(x - i, y - j, bottom), angle),)


def patch_gain(
    index: AssemblyIndex,
    removed: set[int],
    added: tuple[Placement, ...],
    evidence_frames: tuple[dict[str, View], ...],
    *,
    triangles: Callable[[Placement], np.ndarray] = _triangles,
) -> tuple[float, int, list[float]]:
    """Score the exact changed visible rays, including disclosed occluded stock."""
    before_parts = [triangles(index.placements[i]) for i in sorted(removed)]
    after_parts = [triangles(p) for p in added]
    changed_mesh = np.concatenate((*before_parts, *after_parts))
    low = np.maximum(0, np.floor(changed_mesh.min(axis=(0, 1)) / CELL_MM).astype(int) - 1)
    high = np.ceil(changed_mesh.max(axis=(0, 1)) / CELL_MM).astype(int) + 1
    changed_rays = 0
    region_gains = []
    for region in evidence_frames:
        gain = 0.0
        for view in region.values():
            crop = ray_crop(changed_mesh, view.camera)
            if crop is None:
                continue
            window, camera = crop
            depth_axis = int(np.argmax(np.abs(camera.basis[2])))
            slab = tuple(
                slice(None) if a == depth_axis else slice(low[a], high[a]) for a in range(3)
            )
            retained_ids = np.unique(index.owners[slab]).tolist()
            retained = [
                triangles(index.placements[i]) for i in retained_ids if i >= 0 and i not in removed
            ]
            base = rasterize(np.concatenate(retained), camera).depth if retained else -np.inf
            old = (
                np.maximum(base, rasterize(np.concatenate(before_parts), camera).depth)
                if (before_parts)
                else np.broadcast_to(base, (camera.size, camera.size))
            )
            new = np.maximum(base, rasterize(np.concatenate(after_parts), camera).depth)
            changed = ~np.isclose(old, new, rtol=0, atol=RAY_DEPTH_NOISE_MM)
            source = view.source.depth[window][changed]
            gain += float((_loss(source, old[changed]) - _loss(source, new[changed])).sum())
            changed_rays += int(np.count_nonzero(changed))
        region_gains.append(gain)
    return sum(region_gains) / max(changed_rays, 1), changed_rays, region_gains


def reconstruct(
    index: AssemblyIndex,
    neighborhoods: Iterator[tuple[Cell, bool]],
    evidence_frames: tuple[dict[str, View], ...],
    cap: int,
    attempt_limit: int,
    deadline: float,
    checkpoint: Callable[[ReconstructionReport], None] | None = None,
    *,
    retain_material: np.ndarray | None = None,
) -> ReconstructionReport:
    report = ReconstructionReport(attempt_limit)
    tried: set[tuple[tuple[Placement, ...], tuple[int, ...]]] = set()
    for cell, missing in neighborhoods:
        if report.neighborhoods >= MAX_NEIGHBORHOODS:
            report.stop_reason = "neighborhood limit"
            break
        if missing and index.owners[cell] >= 0:
            continue
        report.neighborhoods += 1
        neighborhood_attempts = 0
        best: tuple[float, set[int], tuple[Placement, ...], float, int, list[float], str] | None = (
            None
        )
        for primary in primary_options(cell, missing):
            if monotonic() >= deadline or report.attempts >= attempt_limit:
                report.stop_reason = "deadline" if monotonic() >= deadline else "attempt limit"
                break
            if neighborhood_attempts >= MAX_CANDIDATES_PER_NEIGHBORHOOD:
                break
            key = primary[0].brick_type.part_id
            invalid = any(
                s.start < 0 or s.stop > n
                for part in primary
                for s, n in zip(envelope(part), index.allowed.shape, strict=True)
            )
            removed: set[int] = set()
            if not invalid:
                for p in primary:
                    removed.update(np.unique(index.owners[envelope(p)]).tolist())
                removed.discard(-1)
            attempt = (primary, tuple(sorted(removed)))
            if attempt in tried:
                continue
            tried.add(attempt)
            report.attempts += 1
            neighborhood_attempts += 1
            if invalid:
                report.trial(key, "out of bounds")
                continue
            if any(not inside_protection(p, index.allowed) for p in primary):
                report.trial(key, "protected space")
                continue
            if len(removed) > MAX_REMOVED_PARTS:
                report.trial(key, "too many intersecting placements")
                continue
            if any(index.placements[i].brick_type.shape != "rectangular" for i in removed):
                report.trial(key, "would displace earlier specialized fit")
                continue
            # Preserve the existing foundation. A local surface pass does not move
            # or re-tile any part attached directly to the base plane.
            if any(index.placements[i].position.z == 0 for i in removed):
                report.trial(key, "foundation retained")
                continue
            if retain_material is not None and any(
                retain_material[envelope(index.placements[i])].any() for i in removed
            ):
                report.trial(key, "reinforcement retained")
                continue
            trimmed = not missing and primary[0].brick_type.shape.startswith("curved_slope")
            proposal = repack(index, primary, removed, plates_first=False, trim_curve_roof=trimmed)
            reason = (
                index.replace(removed, proposal, cap, commit=False)
                if proposal
                else ("replacement size limit")
            )
            if reason == "lost direct support" and removed:
                alternative = repack(
                    index, primary, removed, plates_first=not trimmed, trim_curve_roof=False
                )
                if alternative is not None and alternative != proposal:
                    proposal = alternative
                    reason = index.replace(removed, proposal, cap, commit=False)
            if reason or proposal is None:
                report.trial(key, reason or "replacement size limit")
                continue
            if set(proposal) == {index.placements[i] for i in removed}:
                report.trial(key, "identical arrangement")
                continue
            report.scored += 1
            mean_gain, ray_count, regional = patch_gain(index, removed, proposal, evidence_frames)
            total_gain = sum(regional)
            if ray_count < MIN_CHANGED_RAYS:
                report.trial(key, "too few changed rays")
            elif mean_gain < MIN_GEOMETRY_RAY_GAIN_MM:
                report.trial(key, "insufficient continuous-surface improvement")
            elif min(regional) < -RAY_DEPTH_NOISE_MM:
                report.trial(key, "regional depth loss")
            elif best is None or total_gain > best[0]:
                if best is not None:
                    report.trial(best[-1], "better local arrangement")
                best = (total_gain, removed, proposal, mean_gain, ray_count, regional, key)
            else:
                report.trial(key, "better local arrangement")
        if best is not None:
            _, removed, added, mean_gain, ray_count, regional, key = best
            previous = [pose_record(index.placements[i]) for i in sorted(removed)]
            external = sorted(set().union(*(index.links[i] for i in removed)) - removed)
            external_parts = [pose_record(index.placements[i]) for i in external]
            added_ids = list(range(index.next_id, index.next_id + len(added)))
            rejection = index.replace(removed, added, cap)
            if rejection:
                raise ValueError(f"Previously verified patch was rejected: {rejection}")
            report.trial(key, "accepted")
            report.accepted.append(
                {
                    "seed": list(cell),
                    "missingVisibleSeed": missing,
                    "removed": previous,
                    "removedIds": sorted(removed),
                    "added": [pose_record(p) for p in added],
                    "addedIds": added_ids,
                    "externalAttachments": external_parts,
                    "meanDepthGainMmPerChangedRay": mean_gain,
                    "changedRays": ray_count,
                    "regionLossReductionMmRays": regional,
                }
            )
            if checkpoint:
                checkpoint(report)
        if len(report.accepted) >= MAX_ACCEPTED_PATCHES:
            report.stop_reason = "accepted patch limit"
            break
        if report.stop_reason in {"deadline", "attempt limit"}:
            break
    return report
