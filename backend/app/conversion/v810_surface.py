"""Frozen regional views and continuous surface measurements for offline V8.10."""

from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from trimesh.triangles import closest_point

from app.conversion.geometry_first_v8 import CELL_MM, ResourceExhausted
from app.conversion.v8_visuals import Camera, Frame, rasterize
from app.conversion.v83_surface import View, face_normals
from app.conversion.v84_reconstruction import Cell, _ray_points
from app.conversion.v87_refinement import COMPARISON_CAP_MM
from app.conversion.v88_migration import raw_triangles
from app.conversion.v88_pose import MM_PER_LDU, PhysicalPlacement
from app.conversion.v89_experiment import Study

WINDOW = 25  # Odd size preserves the original pixel centers.
HALF_WINDOW = WINDOW // 2
FEATURE_RADIUS = 4
SELECTION_STRIDE = 7
MIN_SOURCE_PIXELS = 10
REGION_SEPARATION_MM = 19.0
REGION_HALF_CELLS = (2, 2, 4)
DISTANCE_SAMPLES_PER_SIDE = 24
MAX_LOCAL_TRIANGLES = 24_000
MAX_DISTANCE_PAIRS = MAX_LOCAL_TRIANGLES * DISTANCE_SAMPLES_PER_SIDE
# All objective terms are expressed in equivalent millimeters.
DISTANCE_WEIGHT = 0.35
NORMAL_WEIGHT_MM = 2.0
CURVATURE_WEIGHT = 0.2
ADDITIONAL_PART_COST_MM = 0.04
SUPPORT_PART_COST_MM = 0.03
CAVITY_CELL_COST_MM = 1.0
RAY_MISMATCH_WEIGHT = 0.05

FEATURES = (
    "flat",
    "smooth curvature",
    "sharp curvature",
    "slope",
    "fine protrusion",
    "concavity",
    "missing exterior",
    "excess exterior",
    "normal discrepancy",
    "depth error",
)


@dataclass(frozen=True, slots=True)
class Region:
    cohort: str
    criterion: str
    view: str
    pixel: tuple[int, int]
    cell: Cell
    missing: bool
    features: tuple[float, ...]


def bounds(region: Region, shape: tuple[int, ...]) -> np.ndarray:
    center = np.asarray(region.cell)
    radius = np.asarray(REGION_HALF_CELLS)
    return np.stack((np.maximum(center - radius, 0), np.minimum(center + radius + 1, shape)))


def region_camera(region: Region, view: View, box: np.ndarray) -> Camera:
    camera = view.camera
    y, x = region.pixel
    middle = (camera.size - 1) / 2
    shift = np.array((x - middle, middle - y)) / camera.pixels_per_mm
    return replace(
        camera, center=camera.center + shift @ camera.basis[:2], size=WINDOW, clip_mm=box
    )


def _features(study: Study, view: View, y: int, x: int) -> tuple[float, ...] | None:
    source, model = view.source, view.assembly
    r = FEATURE_RADIUS
    window = np.s_[y - r : y + r + 1, x - r : x + r + 1]
    ids = source.face[window]
    visible = ids >= 0
    if visible.sum() < MIN_SOURCE_PIXELS:
        return None
    normals = study.head.source_normals[ids[visible]]
    center_normal = study.head.source_normals[int(source.face[y, x])]
    dispersion = float(1 - np.linalg.norm(normals.mean(axis=0)))
    sharpness = float(np.quantile(1 - normals @ center_normal, 0.9))
    projected = np.indices(ids.shape).transpose(1, 2, 0)[visible] - r
    offsets = np.column_stack((projected[:, 1], -projected[:, 0])) / view.camera.pixels_per_mm
    axial = view.camera.basis[2] @ center_normal
    # Remove the local tangent plane before detecting convex or concave changes.
    tangent = offsets @ (view.camera.basis[:2] @ center_normal) / max(abs(axial), 0.25)
    residual = source.depth[window][visible] - source.depth[y, x] + np.sign(axial) * tangent
    present = model.face[window] >= 0
    shared = visible & present
    difference = model.depth[window][shared] - source.depth[window][shared]
    dots = np.einsum(
        "ij,ij->i",
        study.head.source_normals[ids[shared]],
        study.head.body_normals[model.face[window][shared]],
    )
    return (
        -sharpness,
        -abs(dispersion - 0.09) - max(0.0, sharpness - 0.45),
        sharpness,
        1 - float(np.max(np.abs(center_normal))),
        float(max(0, -np.median(residual))) * float(1 - visible.mean() + 0.2),
        float(max(0, np.median(residual))),
        float((visible & ~present).sum() + (difference < -CELL_MM[2]).sum()),
        float((present & ~visible).sum() + (difference > CELL_MM[2]).sum()),
        float((1 - dots).mean()) if len(dots) else 0.0,
        float(np.minimum(abs(difference), COMPARISON_CAP_MM).mean()) if len(difference) else 0.0,
    )


def freeze_regions(study: Study, historical: list[Any], holdout: list[Any]) -> list[Region]:
    candidates: list[Region] = []
    for name, view in study.head.views.items():
        for y in range(HALF_WINDOW, view.camera.size - HALF_WINDOW, SELECTION_STRIDE):
            for x in range(HALF_WINDOW, view.camera.size - HALF_WINDOW, SELECTION_STRIDE):
                if view.source.face[y, x] < 0:
                    continue
                features = _features(study, view, y, x)
                if features is None:
                    continue
                point = _ray_points(view.source.depth, np.array([y]), np.array([x]), view)[0]
                cell = tuple(
                    np.floor((point - 1e-5 * view.camera.basis[2]) / CELL_MM).astype(int).tolist()
                )
                if any(
                    a < 2 or a >= n for a, n in zip(cell, study.index.allowed.shape, strict=True)
                ):
                    continue
                candidates.append(
                    Region(
                        "geometry",
                        "",
                        name,
                        (y, x),
                        cell,
                        bool(view.assembly.depth[y, x] < view.source.depth[y, x] - CELL_MM[2]),
                        features,
                    )
                )
    if not candidates:
        raise ValueError("No visible source samples in the frozen head views.")
    points = np.asarray([candidate.cell for candidate in candidates]) * CELL_MM
    selected: list[Region] = []
    used = np.zeros(len(points), dtype=bool)
    for label, seeds in (("holdout", holdout), ("historical", historical)):
        for cell, missing in seeds:
            distances = np.linalg.norm(points - np.asarray(cell) * CELL_MM, axis=1)
            rank = np.argsort(distances, kind="stable")
            chosen = next((int(i) for i in rank if not used[i]), None)
            if chosen is None:
                raise ValueError("Frozen cohort exceeds the visible sample set.")
            selected.append(
                replace(
                    candidates[chosen],
                    cell=tuple(cell),
                    missing=missing,
                    cohort=label,
                    criterion="archived high-error seed",
                )
            )
            used |= distances < REGION_SEPARATION_MM
            used[chosen] = True
    for feature, name in enumerate(FEATURES):
        order = sorted(range(len(candidates)), key=lambda i: (-candidates[i].features[feature], i))
        chosen = next(i for i in order if not used[i])
        selected.append(replace(candidates[chosen], criterion=name))
        used |= np.linalg.norm(points - points[chosen], axis=1) < REGION_SEPARATION_MM
    return sorted(selected, key=lambda region: region.cohort == "holdout")


def intersects_window(triangles: np.ndarray, box: np.ndarray) -> np.ndarray:
    return np.asarray(
        (triangles.max(axis=1) >= box[0]).all(axis=1)
        & (triangles.min(axis=1) <= box[1]).all(axis=1)
    )


def crop_triangles(triangles: np.ndarray, box: np.ndarray) -> np.ndarray:
    return np.asarray(triangles[intersects_window(triangles, box)])


@lru_cache(maxsize=64)
def authored_mesh(root: Path, part_id: str) -> np.ndarray:
    return raw_triangles(root, part_id)


def authored_world(root: Path, part: PhysicalPlacement) -> np.ndarray:
    local = (
        authored_mesh(root, part.ldraw_id) @ np.asarray(part.source_basis).T + part.source_origin
    )
    return np.asarray(
        (local @ np.asarray(part.pose.rotation).T + part.pose.translation) * MM_PER_LDU
    )


def _points(frame: Frame, triangles: np.ndarray) -> np.ndarray:
    count = int(frame.visible.sum())
    if not count:
        return np.empty((0, 3))
    keep = np.linspace(0, count - 1, min(count, DISTANCE_SAMPLES_PER_SIDE), dtype=int)
    return np.asarray(
        np.einsum("ij,ijk->ik", frame.weights[keep], triangles[frame.face[frame.visible][keep]])
    )


def _distance(points: np.ndarray, target: np.ndarray) -> float | None:
    if not len(points) or not len(target):
        return None
    if len(points) * len(target) > MAX_DISTANCE_PAIRS:
        raise ResourceExhausted("V8.10 regional distance pair limit.")
    nearest = closest_point(  # type: ignore[no-untyped-call]
        np.tile(target, (len(points), 1, 1)), np.repeat(points, len(target), axis=0)
    )
    return float(
        np.linalg.norm(nearest - np.repeat(points, len(target), axis=0), axis=1)
        .reshape(len(points), len(target))
        .min(axis=1)
        .mean()
    )


@dataclass(frozen=True, slots=True)
class SurfaceWindow:
    camera: Camera
    triangles: np.ndarray
    source: Frame
    normals: np.ndarray
    curvature: np.ndarray
    samples: np.ndarray

    @classmethod
    def build(cls, camera: Camera, triangles: np.ndarray) -> "SurfaceWindow":
        if len(triangles) > MAX_LOCAL_TRIANGLES:
            raise ResourceExhausted("V8.10 regional source triangle limit.")
        source = rasterize(triangles, camera)
        normals = face_normals(triangles)
        image = np.zeros((*source.face.shape, 3))
        image[source.visible] = normals[source.face[source.visible]]
        variation = np.zeros(source.face.shape)
        for axis in (0, 1):
            before, after = (
                (np.s_[:-1, :], np.s_[1:, :]) if axis == 0 else (np.s_[:, :-1], np.s_[:, 1:])
            )
            dot = np.einsum("ijk,ijk->ij", image[before], image[after])
            change = np.where(
                source.visible[before] & source.visible[after], np.clip(1 - dot, 0, 2), 0
            )
            variation[before] = np.maximum(variation[before], change)
            variation[after] = np.maximum(variation[after], change)
        return cls(camera, triangles, source, normals, variation, _points(source, triangles))

    def measure(
        self, triangles: np.ndarray, *, added: int = 0, support: int = 0, cavity: int = 0
    ) -> tuple[dict[str, Any], Frame]:
        if len(triangles) > MAX_LOCAL_TRIANGLES:
            raise ResourceExhausted("V8.10 regional assembly triangle limit.")
        model = rasterize(triangles, self.camera)
        shared = self.source.visible & model.visible
        missing = self.source.visible & ~model.visible
        excess = model.visible & ~self.source.visible
        error = np.zeros(self.source.face.shape)
        error[shared] = np.minimum(
            np.abs(self.source.depth[shared] - model.depth[shared]), COMPARISON_CAP_MM
        )
        error[missing | excess] = COMPARISON_CAP_MM
        normal_cos = np.einsum(
            "ij,ij->i",
            self.normals[self.source.face[shared]],
            face_normals(triangles)[model.face[shared]],
        )
        model_samples = _points(model, triangles)
        forward = _distance(self.samples, triangles)
        reverse = _distance(model_samples, self.triangles)
        normal_loss = float((1 - np.clip(normal_cos, -1, 1)).mean()) if len(normal_cos) else 2.0
        count = max(1, int(self.source.visible.sum()))
        curvature_error = float(np.sum(self.curvature * error) / count)
        score = (
            error.sum() / count
            + DISTANCE_WEIGHT
            * sum(value if value is not None else COMPARISON_CAP_MM for value in (forward, reverse))
            + NORMAL_WEIGHT_MM * normal_loss
            + CURVATURE_WEIGHT * curvature_error
            + RAY_MISMATCH_WEIGHT * COMPARISON_CAP_MM * (missing.sum() + excess.sum()) / count
            + ADDITIONAL_PART_COST_MM * max(added, 0)
            + SUPPORT_PART_COST_MM * support
            + CAVITY_CELL_COST_MM * cavity
        )
        return {
            "scoreMm": float(score),
            "frozenCameraDepthLossMmRays": float(error.sum()),
            "sourceToPartMm": forward,
            "partToSourceMm": reverse,
            "sampleCounts": [len(self.samples), len(model_samples)],
            "missingRays": int(missing.sum()),
            "excessRays": int(excess.sum()),
            "normalDiscrepancyDegrees": float(
                np.rad2deg(np.arccos(np.clip(normal_cos, -1, 1))).mean()
            )
            if len(normal_cos)
            else None,
            "curvatureWeightedErrorMm": curvature_error,
            "cappedErrorP95Mm": float(np.quantile(error[self.source.visible | model.visible], 0.95))
            if (self.source.visible | model.visible).any()
            else None,
            "signedSourceIntrusionMm3": None,
        }, model
