"""Prioritize visible colour boundaries and fit a reviewed 4286 slope locally."""

from collections import Counter
from dataclasses import dataclass, field, replace
from time import monotonic

import numpy as np

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import LegoPart
from app.conversion.v8_outputs import placement_triangles_mm
from app.conversion.v8_visuals import Camera, rasterize
from app.conversion.v83_mechanics import (
    LEGAL_ROTATIONS,
    SLOPE_ID,
    AssemblyIndex,
    body_triangles,
    eligible_parts,
    envelope,
    inside_protection,
)
from app.conversion.v83_surface import (
    MISSING_RAY_COST_MM,
    PALETTE_INDEX,
    ColorChoice,
    Samples,
    SurfaceEvidence,
    View,
    apply_colour,
    choose,
    delta_e,
    lab,
)

DEFAULT_SPLIT_ATTEMPTS = 240
DEFAULT_SLOPE_ATTEMPTS = 600
MAX_SLOPE_NEIGHBOR_PARTS = 4
MIN_SPLIT_ERROR_REDUCTION = 1.0  # Mean weighted CIEDE2000 units.
MIN_BOUNDARY_ERROR = 9.0
MIN_CHILD_SAMPLES = 4
MIN_GEOMETRY_RAY_GAIN_MM = 0.2
MIN_CHANGED_RAYS = 6


@dataclass(slots=True)
class ReplacementReport:
    attempt_limit: int
    attempts: int = 0
    accepted: list[dict[str, object]] = field(default_factory=list)
    rejected: Counter[str] = field(default_factory=Counter)
    screened: Counter[str] = field(default_factory=Counter)
    stop_reason: str = "candidate list exhausted"

    def begin(self, deadline: float) -> bool:
        if monotonic() >= deadline:
            self.stop_reason = "refinement deadline"
            return False
        if self.attempts >= self.attempt_limit:
            self.stop_reason = "attempt limit"
            return False
        self.attempts += 1
        return True

    def record(self) -> dict[str, object]:
        return {
            "attemptLimit": self.attempt_limit,
            "attempted": self.attempts,
            "accepted": self.accepted,
            "rejectionCounts": dict(self.rejected),
            "screenedBeforeTrials": dict(self.screened),
            "additionalParts": sum(int(str(item["partCountDelta"])) for item in self.accepted),
            "stopReason": self.stop_reason,
        }


def rectangle_splits(placement: core.BrickPlacement) -> list[tuple[core.BrickPlacement, ...]]:
    section = envelope(placement)
    size = tuple(axis.stop - axis.start for axis in section)
    part_shapes: dict[tuple[int, ...], tuple[LegoPart, int]] = {}
    for part in structural_parts():
        for rotation in (0, 90):
            x, y = part.length_studs, part.width_studs
            if rotation:
                x, y = y, x
            part_shapes.setdefault((x, y, part.height_plates), (part, rotation))
    splits = []
    for axis, length in enumerate(size):
        for split in range(1, length):
            left, right = list(size), list(size)
            left[axis], right[axis] = split, length - split
            sizes = [tuple(left), tuple(right)]
            offsets = [0, split]
            if axis == 2 and length == 3:
                plates = (*size[:2], 1)
                sizes, offsets = [plates] * 3, [0, 1, 2]
            if not all(dims in part_shapes for dims in sizes):
                continue
            children = []
            for dims, offset in zip(sizes, offsets, strict=True):
                part, rotation = part_shapes[dims]
                position = [s.start for s in section]
                position[axis] += offset
                children.append(core.BrickPlacement(part, core.GridPosition(*position), rotation))
            candidate = tuple(children)
            if candidate not in splits:
                splits.append(candidate)
    return splits


def split_colours(
    index: AssemblyIndex,
    evidence: SurfaceEvidence,
    cap: int,
    limit: int,
    deadline: float,
    roi: np.ndarray | None,
) -> ReplacementReport:
    report = ReplacementReport(limit)
    samples = evidence.samples
    ranked = []
    row_groups = samples.for_parts(len(index.placements))
    for idx, rows in enumerate(row_groups):
        if len(rows) < 2 * MIN_CHILD_SAMPLES:
            continue
        placement = index.placements[idx]
        if not rectangle_splits(placement):
            continue
        values = samples.rgb[rows]
        percentiles = lab(np.percentile(values, (10, 90), axis=0))
        span = float(delta_e(percentiles[0], percentiles[1]))
        loss = samples.errors[rows, PALETTE_INDEX[placement.color]]
        if span >= MIN_BOUNDARY_ERROR:
            focus = (
                2
                if roi is not None
                and np.any(
                    (
                        (samples.point_cells[rows] >= roi[0]) & (samples.point_cells[rows] < roi[1])
                    ).all(axis=1)
                )
                else 1
            )
            ranked.append((-focus * float(samples.weights[rows] @ loss) * span, idx))
    for _, idx in sorted(ranked):
        if monotonic() >= deadline or report.attempts >= limit:
            report.begin(deadline)
            break
        original = index.placements[idx]
        rows = row_groups[idx]
        before = choose(original, rows, samples).loss
        candidates = []
        for proposal in rectangle_splits(original):
            if not report.begin(deadline):
                break
            losses = []
            coloured = []
            for child in proposal:
                section = envelope(child)
                selected = samples.point_cells[rows]
                child_rows = rows[
                    (
                        (selected >= [s.start for s in section])
                        & (selected < [s.stop for s in section])
                    ).all(axis=1)
                ]
                if 0 < len(child_rows) < MIN_CHILD_SAMPLES:
                    break
                choice = choose(child, child_rows, samples)
                losses.append(choice.loss)
                coloured.append(apply_colour(child, choice.color))
            gain = (before - sum(losses)) / float(samples.weights[rows].sum())
            if len(coloured) != len(proposal):
                report.rejected["insufficient boundary evidence"] += 1
            elif len({child.color for child in coloured}) < 2 or gain < MIN_SPLIT_ERROR_REDUCTION:
                report.rejected["insufficient colour improvement"] += 1
            else:
                candidates.append((gain, tuple(coloured)))
        for option, (gain, proposal) in enumerate(sorted(candidates, key=lambda item: -item[0])):
            rejection = index.replace({idx}, proposal, cap)
            if rejection:
                report.rejected[rejection] += 1
                continue
            report.accepted.append(
                {
                    "originalIndices": sorted(index.lineage[index.next_id - 1]),
                    "position": [original.position.x, original.position.y, original.position.z],
                    "from": [original.brick_type.part_id],
                    "to": [child.brick_type.part_id for child in proposal],
                    "colours": [child.color for child in proposal],
                    "partCountDelta": len(proposal) - 1,
                    "weightedCiede2000Gain": gain,
                }
            )
            report.rejected["better split accepted"] += len(candidates) - option - 1
            break
    return report


def _ray_window(
    triangles: np.ndarray, camera_view: View
) -> tuple[tuple[slice, slice], np.ndarray] | None:
    window = ray_crop(triangles, camera_view.camera)
    if window is None:
        return None
    section, crop = window
    return section, rasterize(triangles, crop).depth


def ray_crop(triangles: np.ndarray, camera: Camera) -> tuple[tuple[slice, slice], Camera] | None:
    points = (triangles - camera.center) @ camera.basis[:2].T
    pixels = points * (camera.pixels_per_mm, -camera.pixels_per_mm) + (camera.size - 1) / 2
    low = np.maximum(np.floor(pixels.min(axis=(0, 1))).astype(int), 0)
    high = np.minimum(np.ceil(pixels.max(axis=(0, 1))).astype(int) + 1, camera.size)
    if np.any(low >= high):
        return None
    width = int(max(high - low))
    low = np.minimum(low, camera.size - width)
    offset = (low + (width - 1) / 2 - (camera.size - 1) / 2) / camera.pixels_per_mm
    center = camera.center + offset[0] * camera.basis[0] - offset[1] * camera.basis[1]
    x, y = map(int, low)
    crop = replace(camera, center=center, size=width)
    return (slice(y, y + width), slice(x, x + width)), crop


def _loss(source: np.ndarray, assembly: np.ndarray) -> np.ndarray:
    source_present, assembly_present = np.isfinite(source), np.isfinite(assembly)
    both = source_present & assembly_present
    difference = np.zeros_like(source)
    np.subtract(source, assembly, out=difference, where=both)
    difference[source_present ^ assembly_present] = MISSING_RAY_COST_MM
    return np.minimum(np.abs(difference), MISSING_RAY_COST_MM)


@dataclass(slots=True)
class FitView:
    view: View
    owner: np.ndarray
    depth: np.ndarray


def fit_views(evidence: SurfaceEvidence, placement_ids: np.ndarray) -> list[FitView]:
    result = []
    for view in evidence.views.values():
        owner = np.full(view.assembly.face.shape, -1, dtype=np.int32)
        visible = view.assembly.visible
        owner[visible] = placement_ids[evidence.owners[view.assembly.face[visible]]]
        result.append(FitView(view, owner, view.assembly.depth.copy()))
    return result


def slope_gain(
    slope: core.BrickPlacement, removed: set[int], views: list[FitView]
) -> tuple[float, list[tuple[FitView, tuple[slice, slice], np.ndarray, np.ndarray]]]:
    triangles = placement_triangles_mm(slope, body_triangles(SLOPE_ID))
    # Include the full rectangular envelope's projection so lost silhouette
    # rays at the shallow end are counted even outside the slope's own bounds.
    changes = []
    gain = 0.0
    total_changed = 0
    for fit in views:
        window = _ray_window(triangles, fit.view)
        if window is None:
            continue
        section, new_depth = window
        previous, previous_owner = fit.depth[section], fit.owner[section]
        removed_ray = np.isin(previous_owner, sorted(removed))
        retained = np.where(removed_ray, -np.inf, previous)
        candidate_wins = np.isfinite(new_depth) & (new_depth >= retained)
        changed = removed_ray | candidate_wins
        prediction = np.where(candidate_wins, new_depth, retained)
        original = fit.view.source.depth[section]
        # An uncovered ray is charged the maximum even if a hidden part would
        # become visible. The final independent raster checks the actual result.
        gain += float((_loss(original, previous) - _loss(original, prediction))[changed].sum())
        total_changed += int(np.count_nonzero(changed & (previous != prediction)))
        changes.append((fit, section, prediction, candidate_wins))
    return (gain / total_changed if total_changed >= MIN_CHANGED_RAYS else -np.inf), changes


def fit_slopes(
    index: AssemblyIndex,
    evidence: SurfaceEvidence,
    roi_evidence: SurfaceEvidence | None,
    cap: int,
    limit: int,
    deadline: float,
    *,
    audit: list[dict[str, object]] | None = None,
    screening_detail: Counter[str] | None = None,
) -> ReplacementReport:
    report = ReplacementReport(limit)
    part = eligible_parts().get(SLOPE_ID)
    if part is None:
        report.stop_reason = "verified slope geometry unavailable"
        return report
    ids = np.asarray(list(index.placements), dtype=np.int32)
    full = fit_views(evidence, ids)
    roi = fit_views(roi_evidence, ids) if roi_evidence else []
    # Use top-view excess depth to shortlist local patches. Orthogonal views
    # then score the actual hull, including lost silhouettes and recesses.
    hotspots: dict[tuple[int, int, int], float] = {}
    for views, multiplier in ((full, 1), (roi, 2)):
        for fit in views:
            if fit.view.camera.basis[2, 2] < 0.99:
                continue
            shared = fit.view.source.visible & (fit.owner >= 0)
            error = np.zeros_like(fit.depth)
            np.subtract(fit.depth, fit.view.source.depth, out=error, where=shared)
            positions = np.argwhere(shared & (error > MIN_GEOMETRY_RAY_GAIN_MM))
            camera = fit.view.camera
            for y, x in positions:
                world = camera.center.copy()
                world += (x - (camera.size - 1) / 2) / camera.pixels_per_mm * camera.basis[0]
                world -= (y - (camera.size - 1) / 2) / camera.pixels_per_mm * camera.basis[1]
                world += fit.depth[y, x] * camera.basis[2]
                gx, gy, top = world / CELL_MM
                key = (int(np.floor(gx)), int(np.floor(gy)), round(float(top)) - 3)
                hotspots[key] = max(hotspots.get(key, 0), multiplier * float(error[y, x]))
    candidates: dict[tuple[int, int, int, int], float] = {}
    for (x, y, z), priority in hotspots.items():
        if z <= 0:
            continue  # Preserve the source foundation and its placement topology.
        for rotation in LEGAL_ROTATIONS:
            for offset in range(3):
                pose = (
                    x - (offset if rotation % 180 == 0 else 0),
                    y - (offset if rotation % 180 else 0),
                    z,
                    rotation,
                )
                candidates[pose] = max(candidates.get(pose, 0), priority)
    for (x, y, z, angle), _ in sorted(candidates.items(), key=lambda item: (-item[1], item[0])):
        if monotonic() >= deadline or report.attempts >= limit:
            report.begin(deadline)
            break
        slope = core.BrickPlacement(part, core.GridPosition(x, y, z), angle)
        section = envelope(slope)
        if any(
            s.start < 0 or s.stop > n for s, n in zip(section, index.allowed.shape, strict=True)
        ):
            report.screened["out of bounds"] += 1
            continue
        if not inside_protection(slope, index.allowed):
            report.screened["protected space"] += 1
            continue
        removed = set(np.unique(index.owners[section]).tolist()) - {-1}
        cuts_stock = any(
            index.placements[idx].brick_type.shape != "rectangular"
            or not all(
                a.start <= b.start and b.stop <= a.stop
                for a, b in zip(section, envelope(index.placements[idx]), strict=True)
            )
            for idx in removed
        )
        if not 0 < len(removed) <= MAX_SLOPE_NEIGHBOR_PARTS or cuts_stock:
            report.screened["would cut retained placement or exceed patch size"] += 1
            if screening_detail is not None:
                if not removed:
                    screening_detail["empty envelope disallowed"] += 1
                elif len(removed) > MAX_SLOPE_NEIGHBOR_PARTS and cuts_stock:
                    screening_detail["cut retained part and exceed patch bound"] += 1
                elif cuts_stock:
                    screening_detail["cut retained part"] += 1
                else:
                    screening_detail["exceed patch bound"] += 1
            continue
        if not report.begin(deadline):
            break
        gain, changes = slope_gain(slope, removed, full + roi)
        if audit is not None:
            changed = sum(
                int(np.count_nonzero(fit.depth[section] != predicted))
                for fit, section, predicted, _ in changes
            )
            audit.append(
                {
                    "position": [x, y, z],
                    "rotation": angle,
                    "removed": sorted(removed),
                    "changedRays": changed,
                    "depthGainMmPerChangedRay": gain if np.isfinite(gain) else None,
                    "depthGatePassed": bool(gain >= MIN_GEOMETRY_RAY_GAIN_MM),
                    "independentMechanicalGate": index.replace(removed, (slope,), cap, commit=False)
                    or "passed",
                }
            )
        if gain < MIN_GEOMETRY_RAY_GAIN_MM:
            report.rejected["no continuous-surface improvement"] += 1
            continue
        originals = sorted({origin for idx in removed for origin in index.lineage[idx]})
        from_parts = [index.placements[idx].brick_type.part_id for idx in sorted(removed)]
        rejection = index.replace(removed, (slope,), cap)
        if rejection:
            report.rejected[rejection] += 1
            continue
        for fit, window, depth, wins in changes:
            fit.depth[window] = depth
            owners = fit.owner[window]
            owners[np.isin(owners, sorted(removed))] = -1
            owners[wins] = index.next_id - 1
        report.accepted.append(
            {
                "originalIndices": originals,
                "position": [x, y, z],
                "rotation": angle,
                "from": from_parts,
                "to": [SLOPE_ID],
                "partCountDelta": 1 - len(removed),
                "combinedDepthGainMmPerChangedRay": gain,
            }
        )
    return report


def colour_statistics(choice: ColorChoice, rows: np.ndarray, samples: Samples) -> dict[str, object]:
    if not len(rows):
        return {"sampleCount": 0, "meanCiede2000": None}
    values, weights = samples.rgb[rows], samples.weights[rows]
    p10, p50, p90 = np.percentile(values, (10, 50, 90), axis=0)
    bounds = lab(np.asarray((p10, p90)))
    span = float(delta_e(bounds[0], bounds[1]))
    return {
        "sampleCount": len(rows),
        "meanCorrespondenceDistanceMm": float(
            np.average(samples.distances_mm[rows], weights=weights)
        ),
        "p95CorrespondenceDistanceMm": float(np.percentile(samples.distances_mm[rows], 95)),
        "meanNormalAlignment": float(np.average(samples.alignment[rows], weights=weights)),
        "sourceRgbP10": p10.tolist(),
        "sourceRgbMedian": p50.tolist(),
        "sourceRgbP90": p90.tolist(),
        "sourceRgbAreaWeightedMean": np.average(values, axis=0, weights=weights).tolist(),
        "meanCiede2000": choice.mean_error,
        "colourBoundarySpreadCiede2000": span,
        "colourBoundary": span >= MIN_BOUNDARY_ERROR,
    }
