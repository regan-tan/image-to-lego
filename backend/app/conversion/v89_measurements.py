"""Supplemental V8.9 measurements outside the frozen acceptance metrics."""

from typing import Any

import numpy as np

from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v83_mechanics import SLOPE_ID, SLOPE_PROFILE, body_cells, envelope
from app.conversion.v83_surface import SurfaceEvidence
from app.conversion.v84_parts import EXTRA_PART_IDS, _profile
from app.conversion.v84_reconstruction import Placement
from app.conversion.v87_refinement import COMPARISON_CAP_MM

HIGH_ERROR_QUANTILE = 0.95


def measure_physical(parts: tuple[Placement, ...], shape: tuple[int, ...]) -> dict[str, Any]:
    centers, positive, full, volume = physical_cell_masks(parts, shape)
    return {
        "cellCentreOccupancy": int(centers.sum()),
        "positiveVolumeCellIntersection": int(positive.sum()),
        "fullyCoveredCells": int(full.sum()),
        "partiallyCoveredCells": int((positive & ~full).sum()),
        "nominalBodyVolumeMm3": volume * float(np.prod(CELL_MM)),
        "studAndReceiverClutchVolumeIncluded": False,
    }


def physical_cell_masks(
    parts: tuple[Placement, ...], shape: tuple[int, ...]
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    centers = np.zeros(shape, dtype=bool)
    positive = np.zeros(shape, dtype=bool)
    full = np.zeros(shape, dtype=bool)
    volume = 0.0
    for part in parts:
        key = part.brick_type.part_id
        section = envelope(part)
        centers[section] |= body_cells(part, positive_volume=False)
        positive[section] |= body_cells(part, positive_volume=True)
        if key in EXTRA_PART_IDS or key == SLOPE_ID:
            if key == SLOPE_ID:
                xy = np.asarray(SLOPE_PROFILE[2:][::-1])
                breaks, roof = xy.T
                floor = np.zeros(len(breaks) - 1)
                width = 1
            else:
                breaks, roof, floor = _profile(key)
                width = (
                    part.brick_type.length_studs if key == "15068" else part.brick_type.width_studs
                )
            volume += float(np.diff(breaks) @ ((roof[:-1] + roof[1:]) / 2 - floor)) * width
            dx = int(breaks[-1])
            left = np.arange(dx)
            minima = np.interp(left, breaks, roof)
            flat_floor = floor[np.searchsorted(breaks, left + 0.5, side="right") - 1]
            levels = np.arange(part.brick_type.height_plates, dtype=float)
            filled = (levels[None, :] + 1 <= minima[:, None]) & (
                levels[None, :] >= flat_floor[:, None]
            )
            filled = np.broadcast_to(filled[:, None, :], (dx, width, len(levels)))
            if key == "15068":
                filled = filled.swapaxes(0, 1)
            full[section] |= np.rot90(filled, -(part.orientation_degrees // 90), axes=(0, 1))
        else:
            volume += (
                part.brick_type.length_studs
                * part.brick_type.width_studs
                * part.brick_type.height_plates
            )
            full[section] = True
    return centers, positive, full, volume


def region_changes(before: SurfaceEvidence, after: SurfaceEvidence) -> dict[str, Any]:
    report: dict[str, Any] = {}
    for name, view in before.views.items():
        a, b = view.assembly, after.views[name].assembly
        ref = view.source
        mode = np.zeros_like(ref.depth)
        option = np.zeros_like(ref.depth)
        for frame, target in ((a, mode), (b, option)):
            both = ref.visible & frame.visible
            target[both] = np.minimum(
                np.abs(frame.depth[both] - ref.depth[both]), COMPARISON_CAP_MM
            )
            target[ref.visible ^ frame.visible] = COMPARISON_CAP_MM
        union = ref.visible | a.visible | b.visible
        delta = mode - option
        errors = mode[ref.visible]
        high = ref.visible & (mode >= np.quantile(errors, HIGH_ERROR_QUANTILE))
        # Grid-local normal variation is a screen-space curvature proxy.
        normals = np.zeros((*mode.shape, 3))
        normals[ref.visible] = before.source_normals[ref.face[ref.visible]]
        weights = np.ones_like(mode)
        for axis in (0, 1):
            first = [slice(None), slice(None)]
            second = first.copy()
            first[axis], second[axis] = slice(None, -1), slice(1, None)
            left, right = tuple(first), tuple(second)
            valid = ref.visible[left] & ref.visible[right]
            variance = 1 - np.clip(
                np.einsum("...k,...k->...", normals[left], normals[right]), -1, 1
            )
            weights[left] += np.where(valid, variance, 0)
        ca = ref.visible & a.visible & b.visible
        normal_a = before.body_normals[a.face[ca]]
        normal_b = after.body_normals[b.face[ca]]
        normal_ref = normals[ca]

        def angle(predicted: np.ndarray, reference: np.ndarray) -> float:
            cosine = np.einsum("ij,ij->i", predicted, reference)
            return float(np.degrees(np.arccos(np.clip(cosine, -1, 1))).mean())

        report[name] = {
            "highErrorSourceRayCount": int(high.sum()),
            "highErrorCappedGainMmRays": float(delta[high].sum()),
            "raysImproved": int((delta[union] > 1e-6).sum()),
            "raysRegressed": int((delta[union] < -1e-6).sum()),
            "worstRayRegressionMm": float(max(0, -delta[union].min())),
            "worstRayRecoveryMm": float(max(0, delta[union].max())),
            "curvatureWeightedMeanCappedBeforeMm": float(
                np.average(mode[union], weights=weights[union])
            ),
            "curvatureWeightedMeanCappedAfterMm": float(
                np.average(option[union], weights=weights[union])
            ),
            "normalAngleBeforeOnSharedTriplesDegrees": angle(normal_a, normal_ref)
            if ca.any()
            else None,
            "normalAngleAfterOnSharedTriplesDegrees": angle(normal_b, normal_ref)
            if ca.any()
            else None,
        }
    return report
