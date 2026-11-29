"""Reconstruct the V8.10 archive poses and account for nominal material."""

from collections import Counter
from dataclasses import replace
from itertools import product
from math import prod
from typing import Any, cast

import numpy as np

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.geometry_first_v8 import CELL_MM, ResourceExhausted
from app.conversion.v83_mechanics import SLOPE_ID, SLOPE_PROFILE, eligible_parts
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import apply_colour
from app.conversion.v84_parts import _profile
from app.conversion.v84_reconstruction import Cell, pose_record
from app.conversion.v88_fixture import Box
from app.conversion.v88_pose import MM_PER_LDU, UPRIGHT, Matrix, PhysicalPlacement, Pose
from app.conversion.v88_regional import Option, _offset_body
from app.conversion.v89_boundary import intrusion_boxes
from app.conversion.v89_experiment import Study
from app.conversion.v89_local import legacy_box
from app.conversion.v810_reconstruction import constraints, positive_body_cells
from app.conversion.v811_visibility import EPSILON_MM, SEARCH_MM, Limits, Neighborhood, permission

MAX_PARTS_PER_PLAN = 18
MAX_CLIPS_PER_PLAN = 256
VOLUME_EPSILON_MM3 = 1e-7


def physical(row: dict[str, Any]) -> PhysicalPlacement:
    pose = row["pose"]
    return PhysicalPlacement(
        row["part_id"],
        row["ldraw_id"],
        row["color_id"],
        Pose(tuple(pose["translation"]), cast(Matrix, tuple(map(tuple, pose["rotation"])))),
        tuple(row["source_origin"]),
        cast(Matrix, tuple(map(tuple, row["source_basis"]))),
    )


def upright(row: dict[str, Any]) -> BrickPlacement:
    return apply_colour(
        BrickPlacement(
            eligible_parts(expanded=True)[row["partId"]],
            GridPosition(*row["position"]),
            row["rotation"],
        ),
        REFINEMENT_COLORS_BY_KEY[row["colour"]],
    )


def option_from_archive(study: Study, row: dict[str, Any]) -> Option:
    removed = frozenset(row["placementIdsRemoved"])
    if [pose_record(study.index.placements[i]) for i in sorted(removed)] != row["removed"]:
        raise ValueError("Archived removal poses do not match the frozen assembly.")
    if (
        len(removed) > MAX_PARTS_PER_PLAN
        or len(row["upright"]) + len(row["offset"]) > MAX_PARTS_PER_PLAN
    ):
        raise ResourceExhausted("V8.11 archived pose limit.")
    return Option(
        row["method"],
        removed,
        tuple(map(upright, row["upright"])),
        tuple(map(physical, row["offset"])),
    )


def independent_checks(study: Study, option: Option, strict: dict[str, Any]) -> dict[str, Any]:
    # The graph check otherwise returns at the material guard. This copy is
    # diagnostic-only, with read-only placement/link tables and no commit.
    mechanically_allowed = study.index.allowed.copy()
    for cell in positive_body_cells(option.upright):
        if all(0 <= v < n for v, n in zip(cell, mechanically_allowed.shape, strict=True)):
            mechanically_allowed[cell] = True
    diagnostic = replace(study, index=replace(study.index, allowed=mechanically_allowed))
    observed = constraints(diagnostic, option)
    checks = {
        k: v for k, v in observed["independent"].items() if k != "historical material permission"
    }
    return {
        "checks": checks,
        "independentFailures": [k for k, v in checks.items() if v is False],
        "unevaluatedChecks": [k for k, v in checks.items() if v is None],
        "graphTransactionRejection": observed["legacyTransactionRejection"],
        "requiredRetainedInterfaces": strict["requiredRetainedInterfaces"],
        "missingRetainedInterfaces": strict["missingRetainedInterfaces"],
        "mixedNominalEvidence": observed["mixedNominalEvidence"],
        "nominalMechanicalPass": all(checks.values()),
    }


def body_clips(boxes: list[Box], allowed: np.ndarray) -> list[tuple[Cell, np.ndarray]]:
    result = [
        (cell, np.asarray(clip, dtype=float) * MM_PER_LDU)
        for body in boxes
        for cell, clip in intrusion_boxes(body, allowed).items()
    ]
    if len(result) > MAX_CLIPS_PER_PLAN:
        raise ResourceExhausted("V8.11 material clip ceiling.")
    return result


def enclosure(triangles: np.ndarray) -> np.ndarray:
    return np.stack((triangles.min(axis=(0, 1)), triangles.max(axis=(0, 1))))


def enclosure_clips(box: np.ndarray, allowed: np.ndarray) -> list[tuple[Cell, np.ndarray]]:
    # Round outwards to whole LDU only for conservative clip accounting.
    return body_clips(
        [
            Box(
                tuple(np.floor(box[0] / MM_PER_LDU).astype(int)),
                tuple(np.ceil(box[1] / MM_PER_LDU).astype(int)),
            )
        ],
        allowed,
    )


def exact_boxes(option: Option) -> list[Box]:
    return [
        *(legacy_box(p) for p in option.upright if p.brick_type.shape == "rectangular"),
        *map(_offset_body, option.offset),
    ]


def profile_clips(
    part: BrickPlacement, allowed: np.ndarray
) -> list[tuple[Cell, np.ndarray, float]]:
    """Integrate the reviewed extruded profile inside each historical cell."""
    key = part.brick_type.part_id
    if key == SLOPE_ID:
        breaks, roof = np.asarray(SLOPE_PROFILE[2:][::-1]).T
        floor = np.zeros(len(breaks) - 1)
    else:
        breaks, roof, floor = _profile(key)
    rotation = np.asarray(UPRIGHT[part.orientation_degrees])
    local_axis = 1 if key == "15068" else 0
    axis = int(np.flatnonzero(rotation[:, local_axis])[0])
    transverse = 1 - axis
    outer = legacy_box(part)
    outer_mm = np.asarray(outer) * MM_PER_LDU
    result = []
    for cell, clip in body_clips([outer], allowed):
        longitudinal = (
            clip[:, axis] - outer_mm[0, axis]
            if rotation[axis, local_axis] > 0
            else outer_mm[1, axis] - clip[::-1, axis]
        ) / CELL_MM[axis]
        low, high = (clip[:, 2] - outer_mm[0, 2]) / CELL_MM[2]
        area = 0.0
        for i, bottom in enumerate(floor):
            a = max(longitudinal[0], breaks[i])
            b = min(longitudinal[1], breaks[i + 1])
            lower = max(bottom, low)
            if a >= b or lower >= high:
                continue
            rise = (roof[i + 1] - roof[i]) / (breaks[i + 1] - breaks[i])
            endpoints = [a, b]
            if rise:
                for height in (lower, high):
                    crossing = breaks[i] + (height - roof[i]) / rise
                    if a < crossing < b:
                        endpoints.append(crossing)
            x = np.asarray(sorted(endpoints))
            z = np.clip(roof[i] + (x - breaks[i]) * rise, lower, high) - lower
            area += float(np.diff(x) @ ((z[:-1] + z[1:]) / 2))
        volume = area * CELL_MM[axis] * CELL_MM[2] * (clip[1, transverse] - clip[0, transverse])
        if volume > VOLUME_EPSILON_MM3:
            result.append((cell, clip, float(volume)))
    return result


def map_probe(neighborhood: Neighborhood, point: np.ndarray) -> dict[str, Any]:
    observations = neighborhood.observe(point)
    ids, nearest, distance = neighborhood.nearest(point)
    normals = neighborhood.source.normals
    defect = neighborhood.source.defect_distance(point)
    k = int(distance.argmin()) if len(distance) else 0
    unsigned = float(distance[k]) if len(ids) and distance[k] <= SEARCH_MM else None
    signed = None
    normal_dispersion = None
    if unsigned is not None:
        nearby = ids[distance <= unsigned + 0.8]
        normal_dispersion = float(1 - np.linalg.norm(normals[nearby].mean(axis=0)))
        outward = float((point - nearest[k]) @ normals[ids[k]])
        if (
            defect > 3.2
            and normal_dispersion < 0.02
            and unsigned <= 3.2
            and any(hit.state == "before first surface" for hit in observations)
        ):
            signed = outward
    return {
        "pointMm": point.tolist(),
        "unsignedDistanceMm": unsigned,
        "firstHitStates": [hit.state for hit in observations],
        "crossings": [hit.crossings for hit in observations],
        "localNormalProjectionMm": signed,
        "normalDispersion": normal_dispersion,
        "defectDistanceMm": defect if np.isfinite(defect) else None,
    }


def inspect_material(
    neighborhood: Neighborhood,
    clips: list[tuple[Cell, np.ndarray]],
    exact: bool,
    boxes: list[np.ndarray],
    protected: bool,
    excess: int | None,
    probes: dict[tuple[float, ...], dict[str, Any]],
    *,
    profile_volume_mm3: float | None = None,
) -> dict[str, Any]:
    states: Counter[str] = Counter()
    unsigned = []
    normal_outward = []
    defects = []
    free_sample_volume = 0.0
    uncertain_sample_volume = 0.0
    volume = 0.0
    radius = 0.0
    all_distances_known = True
    for _, clip in clips:
        increment = float(prod(clip[1] - clip[0]))
        volume += increment
        # Sub-box midpoints cover the entire clip. Distance to a triangle
        # union is 1-Lipschitz, yielding a conservative maximum interval.
        radius = max(radius, float(np.linalg.norm(clip[1] - clip[0])) / 4)
        for offset in product((0.25, 0.75), repeat=3):
            point = clip[0] + np.asarray(offset) * (clip[1] - clip[0])
            key = tuple(point.tolist())
            if key not in probes:
                probes[key] = map_probe(neighborhood, point)
            row = probes[key]
            hit = row["firstHitStates"]
            states.update(hit)
            if row["unsignedDistanceMm"] is None:
                all_distances_known = False
            else:
                unsigned.append(row["unsignedDistanceMm"])
            if row["defectDistanceMm"] is not None:
                defects.append(row["defectDistanceMm"])
            projection = row["localNormalProjectionMm"]
            if projection is not None:
                normal_outward.append(projection)
            if (
                projection is not None
                and projection > EPSILON_MM
                and hit.count("before first surface") >= 2
            ):
                free_sample_volume += increment / 8
            else:
                uncertain_sample_volume += increment / 8
    # Per-body patch certification covers the entire body, even the portion
    # inside the historical mask. The candidate budget is cumulative.
    certified = (
        [neighborhood.planar_patch(box) for box in boxes]
        if exact and clips and not protected
        else []
    )
    local_patches = bool(certified) and all(patch is not None for patch in certified)
    volumes: list[float] = []
    deviations: list[float] = []
    reason = (
        "strict body permission"
        if not clips
        else "protected space"
        if protected
        else "unresolved source patch"
    )
    if clips and not exact:
        reason = "enclosure only"
    elif local_patches:
        limits = Limits()
        for patch, box in zip(certified, boxes, strict=True):
            reason, depth, approximation = permission(
                patch,
                box,
                protected=protected,
                excess_rays=excess,
                limits=limits,
                spent_region_mm3=sum(volumes),
            )
            if depth is not None and approximation is not None:
                deviations.append(depth)
                volumes.append(approximation)
            if reason != "bounded planar approximation":
                break
        if reason == "bounded planar approximation" and sum(volumes) > limits.candidate_volume_mm3:
            reason = "approximation budget"
    return {
        "historicalVolumeExactNominalSumMm3": volume if exact else profile_volume_mm3,
        "probeGeometry": "reviewed nominal boxes" if exact else "enclosure of excluded clips",
        "historicalVolumeUpperSumMm3": volume,
        "nominalBodiesMayOverlap": True,
        "historicalCellsTouched": len({c for c, _ in clips}),
        "clipFartherThanObservedNeighborhood": not all_distances_known,
        "maxClipUnsignedSampleMm": max(unsigned) if unsigned else None,
        "maxClipUnsignedUpperMm": max(unsigned) + radius
        if unsigned and all_distances_known
        else None,
        "maxLocalNormalProjectionSampleMm": max(normal_outward) if normal_outward else None,
        "nearestDefectSampleMm": min(defects) if defects else None,
        "rayStates": dict(states),
        "multiViewFreeSpaceSampledBoxMm3": free_sample_volume,
        "unresolvedSampledBoxMm3": uncertain_sample_volume,
        "planarPolicyReason": reason,
        "planarMaxOutwardMm": max(deviations) if deviations else None,
        "planarExteriorVolumeMm3": sum(volumes) if volumes else None,
    }
