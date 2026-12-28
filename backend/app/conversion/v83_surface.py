"""Visible colour correspondence and shared-frame measurements for offline V8.3."""

from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from app.conversion import core
from app.conversion.colors import LEGO_COLOR_CATALOGUE, LegoColor
from app.conversion.geometry_first_v8 import CELL_MM, ResourceExhausted, SourceGeometry
from app.conversion.v8_appearance import srgb_to_linear
from app.conversion.v8_outputs import placement_triangles_mm
from app.conversion.v8_visuals import (
    DEPTH_SIZE,
    OPPOSITE_SIDE,
    VISUAL_VIEWS,
    Camera,
    Frame,
    camera_for,
    compare_depth,
    rasterize,
)
from app.conversion.v83_mechanics import body_triangles
from app.conversion.v83_palette import PALETTE, REFINEMENT_COLORS_BY_KEY, verified

# One stud plus one plate within the fixed physical frame. Normals must agree
# within 60 degrees. At shared rays the positional difference is purely axial.
COLOR_DISTANCE_MM = float(np.hypot(CELL_MM[0], CELL_MM[2]))
MIN_NORMAL_DOT = 0.5
MAX_MATCH_ERROR = 45.0  # Robust loss cap, in CIEDE2000 units.
MISSING_RAY_COST_MM = 2 * CELL_MM[0]
MAX_BODY_TRIANGLES = 160_000
COLOUR_SAMPLE_BATCH = 16_384
ORTHOGRAPHIC_VIEWS = {
    **{key: VISUAL_VIEWS[key] for key in ("front", "side", "rear", "top")},
    "opposite-side": OPPOSITE_SIDE,
}


def lab(rgb: np.ndarray) -> np.ndarray:
    linear = srgb_to_linear(np.asarray(rgb, dtype=float) / 255)
    xyz = (
        linear
        @ np.array(
            [
                [0.4124, 0.2126, 0.0193],
                [0.3576, 0.7152, 0.1192],
                [0.1805, 0.0722, 0.9505],
            ]
        )
    ) / (0.95047, 1, 1.08883)
    x, y, z = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116).T
    return np.column_stack((116 * y - 16, 500 * (x - y), 200 * (y - z)))


def delta_e(source: np.ndarray, palette: np.ndarray) -> np.ndarray:
    """CIEDE2000 with unit parametric weights, broadcast over the input arrays."""
    l1, a1, b1 = np.moveaxis(source, -1, 0)
    l2, a2, b2 = np.moveaxis(palette, -1, 0)
    c = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    g = 0.5 * (1 - np.sqrt(c**7 / (c**7 + 25**7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1, h2 = np.arctan2(b1, a1) % (2 * np.pi), np.arctan2(b2, a2) % (2 * np.pi)
    chromatic = c1 * c2 != 0
    dh = (h2 - h1 + np.pi) % (2 * np.pi) - np.pi
    dh = np.where(chromatic, dh, 0)
    hsum = h1 + h2
    hmean = np.where(
        ~chromatic,
        hsum,
        np.where(
            np.abs(h2 - h1) <= np.pi,
            hsum / 2,
            (hsum + np.where(hsum < 2 * np.pi, 2 * np.pi, -2 * np.pi)) / 2,
        ),
    )
    mean_l = (l1 + l2) / 2
    mean_c = (c1 + c2) / 2
    t = (
        1
        - 0.17 * np.cos(hmean - np.pi / 6)
        + 0.24 * np.cos(2 * hmean)
        + 0.32 * np.cos(3 * hmean + np.pi / 30)
        - 0.20 * np.cos(4 * hmean - 63 * np.pi / 180)
    )
    l_weight = 1 + 0.015 * (mean_l - 50) ** 2 / np.sqrt(20 + (mean_l - 50) ** 2)
    hue_rotation = (
        -2
        * np.sqrt(mean_c**7 / (mean_c**7 + 25**7))
        * np.sin(np.deg2rad(60 * np.exp(-(((np.rad2deg(hmean) - 275) / 25) ** 2))))
    )
    dl = (l2 - l1) / l_weight
    dc = (c2 - c1) / (1 + 0.045 * mean_c)
    d_h = (2 * np.sqrt(c1 * c2) * np.sin(dh / 2)) / (1 + 0.015 * mean_c * t)
    return np.asarray(np.sqrt(np.maximum(0, dl**2 + dc**2 + d_h**2 + hue_rotation * dc * d_h)))


def face_normals(triangles: np.ndarray) -> np.ndarray:
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    return np.asarray(normals / np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-12))


def assembly_bodies(placements: tuple[core.BrickPlacement, ...]) -> tuple[np.ndarray, np.ndarray]:
    surfaces = []
    owners = []
    for index, placement in enumerate(placements):
        triangles = placement_triangles_mm(placement, body_triangles(placement.brick_type.part_id))
        surfaces.append(triangles)
        owners.append(np.full(len(triangles), index, dtype=np.int32))
    if sum(map(len, surfaces)) > MAX_BODY_TRIANGLES:
        raise ResourceExhausted("Shape-aware body triangle limit exceeded.")
    if not surfaces:
        return np.empty((0, 3, 3)), np.empty(0, dtype=np.int32)
    return np.concatenate(surfaces), np.concatenate(owners)


@dataclass(frozen=True, slots=True)
class View:
    camera: Camera
    source: Frame
    assembly: Frame


@dataclass(frozen=True, slots=True)
class Samples:
    owner: np.ndarray
    ray: np.ndarray
    point_cells: np.ndarray
    source_points_mm: np.ndarray
    rgb: np.ndarray
    distances_mm: np.ndarray
    alignment: np.ndarray
    weights: np.ndarray
    errors: np.ndarray

    def for_parts(self, count: int) -> list[np.ndarray]:
        order = np.argsort(self.owner, kind="stable")
        offsets = np.searchsorted(self.owner[order], np.arange(count + 1))
        return list(np.split(order, offsets[1:-1]))


@dataclass(frozen=True, slots=True)
class SurfaceEvidence:
    views: dict[str, View]
    owners: np.ndarray
    source_normals: np.ndarray
    body_normals: np.ndarray
    visible: np.ndarray
    samples: Samples
    rejected: dict[str, int]


def capture(
    source: SourceGeometry,
    placements: tuple[core.BrickPlacement, ...],
    bounds: np.ndarray,
    *,
    clip: bool = False,
    reference: dict[str, View] | None = None,
) -> SurfaceEvidence:
    source_triangles = source.vertices_mm[source.faces]
    source_normals = face_normals(source_triangles)
    bodies, owners = assembly_bodies(placements)
    normals = face_normals(bodies)
    visible = np.zeros(len(placements), dtype=bool)
    rows: list[list[np.ndarray]] = [[] for _ in range(8)]
    views = {}
    rejected = {"outsideDistance": 0, "normalMismatch": 0, "materialUnavailable": 0}
    for view_index, (name, axes) in enumerate(ORTHOGRAPHIC_VIEWS.items()):
        camera = (
            reference[name].camera if reference else camera_for(bounds, axes, DEPTH_SIZE, clip=clip)
        )
        original = reference[name].source if reference else rasterize(source_triangles, camera)
        assembly = rasterize(bodies, camera)
        views[name] = View(camera, original, assembly)
        visible[owners[assembly.face[assembly.visible]]] = True
        shared = original.visible & assembly.visible
        source_ids, assembly_ids = original.face[shared], assembly.face[shared]
        distance = np.abs(original.depth[shared] - assembly.depth[shared])
        align = np.einsum("ij,ij->i", source_normals[source_ids], normals[assembly_ids])
        near = distance <= COLOR_DISTANCE_MM
        match = near & (align >= MIN_NORMAL_DOT)
        rejected["outsideDistance"] += int(np.count_nonzero(~near))
        rejected["normalMismatch"] += int(np.count_nonzero(near & ~match))
        matched_pixels = shared.copy()
        matched_pixels[shared] = match
        source_weights = original.weights[matched_pixels[original.visible]]
        rgb: np.ndarray | None
        if source.surface_appearance is not None:
            rgb, valid = source.surface_appearance.sample(source_ids[match], source_weights)
            if not valid.all():
                rejected["materialUnavailable"] += int(np.count_nonzero(~valid))
                matched_pixels[matched_pixels] = valid
                match[match] = valid
                rgb = rgb[valid]
                source_weights = source_weights[valid]
        else:
            rgb = (
                source.appearance.sample(source_ids[match], source_weights)
                if source.appearance
                else None
            )
        if rgb is None:
            rejected["materialUnavailable"] += int(np.count_nonzero(match))
            continue
        if not len(rgb):
            continue
        matched_faces = assembly_ids[match]
        assembly_weights = assembly.weights[matched_pixels[assembly.visible]]
        points = np.einsum("ij,ijk->ik", assembly_weights, bodies[matched_faces])
        source_points = np.einsum("ij,ijk->ik", source_weights, source_triangles[source_ids[match]])
        # Source surface area is apportioned across projections by its normal's
        # visible L1 norm. A small step inward assigns seam rays deterministically.
        normal = source_normals[source_ids[match]]
        visible_l1 = np.abs(normal[:, :2]).sum(axis=1) + np.maximum(normal[:, 2], 0)
        weight = camera.pixels_per_mm**-2 / np.maximum(visible_l1, MIN_NORMAL_DOT)
        for batch, values in zip(
            rows,
            (
                owners[matched_faces],
                np.flatnonzero(matched_pixels) + view_index * camera.size**2,
                (points - 1e-5 * normals[matched_faces]) / CELL_MM,
                source_points,
                rgb,
                distance[match],
                align[match],
                weight,
            ),
            strict=True,
        ):
            batch.append(values)
    if rows[0]:
        owner, ray, points, source_points, rgb, distance, alignment, weight = (
            np.concatenate(batch) for batch in rows
        )
    else:
        owner = np.empty(0, dtype=np.int32)
        ray = np.empty(0, dtype=np.int32)
        points = source_points = rgb = np.empty((0, 3))
        distance = alignment = weight = np.empty(0)
    errors = np.empty((len(rgb), len(PALETTE)), dtype=np.float32)
    for start in range(0, len(rgb), COLOUR_SAMPLE_BATCH):
        section = slice(start, start + COLOUR_SAMPLE_BATCH)
        errors[section] = delta_e(lab(rgb[section])[:, None, :], PALETTE_LAB[None, :, :])
    return SurfaceEvidence(
        views,
        owners,
        source_normals,
        normals,
        visible,
        Samples(owner, ray, points, source_points, rgb, distance, alignment, weight, errors),
        rejected,
    )


PALETTE_INDEX = {color.key: i for i, color in enumerate(PALETTE)}
PALETTE_LAB = lab(np.asarray([color.rgb for color in PALETTE]))


@dataclass(frozen=True, slots=True)
class ColorChoice:
    color: LegoColor
    loss: float
    mean_error: float | None
    candidates: tuple[LegoColor, ...]


def choose(
    placement: core.BrickPlacement,
    rows: np.ndarray,
    samples: Samples,
    *,
    original_palette_only: bool = False,
) -> ColorChoice:
    part = placement.brick_type
    palette = LEGO_COLOR_CATALOGUE if original_palette_only else PALETTE
    allowed = [i for i, color in enumerate(palette) if verified(part, color)]
    candidates = tuple(PALETTE[i] for i in allowed)
    if not len(rows):
        fallback = REFINEMENT_COLORS_BY_KEY[placement.color]
        if fallback not in candidates:
            fallback = candidates[0]
        return ColorChoice(fallback, 0, None, candidates)
    errors = samples.errors[rows][:, allowed]
    weights = samples.weights[rows]
    loss = weights @ np.minimum(errors, MAX_MATCH_ERROR)
    best = int(np.argmin(loss))
    return ColorChoice(
        candidates[best],
        float(loss[best]),
        float(weights @ errors[:, best] / weights.sum()),
        candidates,
    )


def apply_colour(placement: core.BrickPlacement, color: LegoColor) -> core.BrickPlacement:
    return replace(
        placement,
        color=color.key,
        color_id=color.color_id,
        color_name=color.name,
        color_hex=color.hex,
    )


def evaluate_colours(
    placements: tuple[core.BrickPlacement, ...],
    evidence: SurfaceEvidence,
    rows: np.ndarray | None = None,
) -> dict[str, object]:
    samples = evidence.samples
    indices = np.asarray([PALETTE_INDEX[p.color] for p in placements], dtype=int)
    errors = samples.errors[np.arange(len(samples.owner)), indices[samples.owner]]
    weights, owners = samples.weights, samples.owner
    if rows is not None:
        errors, weights, owners = errors[rows], weights[rows], owners[rows]
    return {
        "sampleCount": len(errors),
        "meanCiede2000": float(np.average(errors, weights=weights)) if len(errors) else None,
        "sampledVisibleParts": len(np.unique(owners)),
        "p95Ciede2000Unweighted": float(np.percentile(errors, 95)) if len(errors) else None,
    }


def depth_measurement(
    view: View, source_normals: np.ndarray, body_normals: np.ndarray
) -> dict[str, Any]:
    measured = compare_depth(view.source, view.assembly)
    shared = view.source.visible & view.assembly.visible
    difference = np.abs(view.source.depth[shared] - view.assembly.depth[shared])
    missing = float(measured["missingVisiblePixels"] or 0)
    excess = float(measured["excessVisiblePixels"] or 0)
    count = len(difference) + missing + excess
    # Keep shared error unbounded in its own field. For the combined loss, a
    # silhouette mismatch costs at least as much as a matched ray could cost.
    combined = (
        np.minimum(difference, MISSING_RAY_COST_MM).sum() + (missing + excess) * MISSING_RAY_COST_MM
    )
    dot = np.einsum(
        "ij,ij->i",
        source_normals[view.source.face[shared]],
        body_normals[view.assembly.face[shared]],
    )
    areas = view.camera.pixels_per_mm**-2
    return {
        **measured,
        "pixelsPerMm": view.camera.pixels_per_mm,
        "combinedDepthLossMm": float(combined / max(count, 1)),
        "combinedLossSum": float(combined),
        "combinedRayCount": int(count),
        "meanNormalAngleDegrees": (
            float(np.rad2deg(np.arccos(np.clip(dot, -1, 1))).mean()) if len(dot) else None
        ),
        "missingProjectedAreaMm2": missing * areas,
        "excessProjectedAreaMm2": excess * areas,
    }
