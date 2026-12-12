"""Bounded source-depth and nominal-face evidence for offline pose ordering."""

from collections import defaultdict, deque
from time import monotonic

import numpy as np

from app.conversion import specialised_qualification as qualification
from app.conversion.core import PLATE_HEIGHT_MM, STUD_WIDTH_MM, BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Work, WorkLimit
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_surface import View

# Frozen pilot regions have five 160-pixel orthographic views. Sampling avoids
# interpreting visibility boundaries or a large depth step as a surface normal.
SAMPLE_STRIDE = 16
MAX_VIEWS = 5
MAX_VIEW_SIZE = 160
MAX_DEPTH_STEP_MM = 4.0
PLANE_DISTANCE_SCALE_MM = 8.0
MIN_SOURCE_SAMPLES = 3
FLAT_AXIS_COSINE = 0.995
MAX_DOMAIN_POSES = 2436  # 7 identities * 4 turns * (24 originals + 63 alternatives)
MAX_POSE_SAMPLES = 16
MAX_RANKING_FACE_COMPARISONS = 5_000_000


def source_samples(views: dict[str, View], work: Work) -> tuple[np.ndarray, np.ndarray]:
    """Return canonical millimetre points and normals from bounded visible stencils."""
    if len(views) > MAX_VIEWS:
        raise ValueError("Too many source views for surface prioritisation")
    points: list[np.ndarray] = []
    normals: list[np.ndarray] = []
    for view in views.values():
        camera, frame = view.camera, view.source
        if camera.distance is not None or camera.size > MAX_VIEW_SIZE or camera.pixels_per_mm <= 0:
            raise ValueError("Surface prioritisation requires bounded orthographic views")
        for row in range(1, camera.size - 1, SAMPLE_STRIDE):
            for col in range(1, camera.size - 1, SAMPLE_STRIDE):
                work.charge("ranking source pixels", 5)
                coords = (
                    (row, col),
                    (row, col - 1),
                    (row, col + 1),
                    (row - 1, col),
                    (row + 1, col),
                )
                if not all(
                    frame.face[y, x] >= 0 and np.isfinite(frame.depth[y, x]) for y, x in coords
                ):
                    continue
                centre, left, right, up, down = (float(frame.depth[y, x]) for y, x in coords)
                if (
                    max(abs(value - centre) for value in (left, right, up, down))
                    > MAX_DEPTH_STEP_MM
                ):
                    continue
                dx = (right - left) * camera.pixels_per_mm / 2
                dy = (up - down) * camera.pixels_per_mm / 2
                normal = camera.basis[2] - dx * camera.basis[0] - dy * camera.basis[1]
                normal /= np.linalg.norm(normal)
                x = (col - (camera.size - 1) / 2) / camera.pixels_per_mm
                y = ((camera.size - 1) / 2 - row) / camera.pixels_per_mm
                point = (
                    camera.center
                    + x * camera.basis[0]
                    + y * camera.basis[1]
                    + centre * camera.basis[2]
                )
                points.append(point)
                normals.append(normal)
    work.counts["ranking valid source samples"] += len(points)
    return np.asarray(points, dtype=float).reshape(-1, 3), np.asarray(normals, dtype=float).reshape(
        -1, 3
    )


def face_descriptors(part_id: str, angle: int) -> tuple[np.ndarray, np.ndarray]:
    """Use actual reviewed nominal faces, retaining their direction and planes."""
    placement = BrickPlacement(PART_BY_ID[part_id], GridPosition(0, 0, 0), angle, "black")
    triangles = qualification.body_triangles_mm(placement)
    normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normal, axis=1)
    valid = lengths > 1e-10
    return triangles[valid].mean(axis=1), normal[valid] / lengths[valid, None]


def compatibility(
    placement: BrickPlacement,
    points: np.ndarray,
    normals: np.ndarray,
    face_points: np.ndarray,
    face_normals: np.ndarray,
    work: Work | None = None,
) -> float:
    """Mean best face alignment, reduced continuously by distance to its plane."""
    part = placement.brick_type
    dx, dy = (part.length_studs, part.width_studs)
    if placement.orientation_degrees in (90, 270):
        dx, dy = dy, dx
    anchor = np.asarray(
        (
            placement.position.x * STUD_WIDTH_MM,
            placement.position.y * STUD_WIDTH_MM,
            placement.position.z * PLATE_HEIGHT_MM,
        )
    )
    local = points - anchor
    inside = (
        (local[:, 0] >= 0)
        & (local[:, 0] <= dx * STUD_WIDTH_MM)
        & (local[:, 1] >= 0)
        & (local[:, 1] <= dy * STUD_WIDTH_MM)
        & (local[:, 2] >= -PLATE_HEIGHT_MM)
        & (local[:, 2] <= (part.height_plates + 1) * PLATE_HEIGHT_MM)
    )
    if int(inside.sum()) < MIN_SOURCE_SAMPLES or not len(face_normals):
        return 0.0
    indices = np.flatnonzero(inside)
    if len(indices) > MAX_POSE_SAMPLES:
        indices = indices[np.linspace(0, len(indices) - 1, MAX_POSE_SAMPLES, dtype=int)]
    local, normals = local[indices], normals[indices]
    if work is not None:
        work.charge("ranking face comparisons", len(local) * len(face_normals))
        if work.counts["ranking face comparisons"] > MAX_RANKING_FACE_COMPARISONS:
            raise WorkLimit("ranking face comparison limit")
    alignment = np.abs(normals @ face_normals.T)
    distance = np.abs(np.einsum("ijk,jk->ij", local[:, None, :] - face_points, face_normals))
    return float(np.max(alignment * np.exp(-distance / PLANE_DISTANCE_SCALE_MM), axis=1).mean())


def interleave(groups: dict[str, list[BrickPlacement]]) -> list[BrickPlacement]:
    """Round-robin identities and redistribute exhausted groups deterministically."""
    pending = [deque(group) for group in groups.values()]
    result = []
    while pending:
        remaining = []
        for group in pending:
            result.append(group.popleft())
            if group:
                remaining.append(group)
        pending = remaining
    return result


def ordered_poses(
    poses: tuple[BrickPlacement, ...], mode: str, views: dict[str, View], work: Work
) -> list[BrickPlacement]:
    if len(poses) > MAX_DOMAIN_POSES:
        raise ValueError("Pose domain exceeds the reviewed ranking bound")
    started = monotonic()
    groups: dict[str, list[BrickPlacement]] = defaultdict(list)
    for pose in poses:
        groups[pose.brick_type.part_id].append(pose)
    try:
        if mode == "surface":
            points, normals = source_samples(views, work)
            if len(normals) < MIN_SOURCE_SAMPLES or (
                np.max(np.abs(normals[0])) >= FLAT_AXIS_COSINE
                and np.all(np.abs(normals @ normals[0]) >= FLAT_AXIS_COSINE)
            ):
                work.charge("ranking ambiguous regions")
                work.charge("ranking ordering poses", len(poses))
                return interleave(groups)
            descriptors = {}
            memory = points.nbytes + normals.nbytes
            for part_id, group in groups.items():
                for angle in sorted({p.orientation_degrees for p in group}):
                    centres, directions = face_descriptors(part_id, angle)
                    work.charge("ranking descriptor geometries")
                    work.charge("ranking descriptor faces", len(centres))
                    descriptors[part_id, angle] = (centres, directions)
                    memory += centres.nbytes + directions.nbytes
            work.counts["ranking descriptor bytes max"] = max(
                work.counts["ranking descriptor bytes max"], memory
            )
            for part_id, group in groups.items():
                ranked = []
                for index, pose in enumerate(group):
                    work.charge("ranking pose descriptors")
                    score = compatibility(
                        pose, points, normals, *descriptors[part_id, pose.orientation_degrees], work
                    )
                    ranked.append((-score, index, pose))
                groups[part_id] = [pose for _, _, pose in sorted(ranked, key=lambda row: row[:2])]
        elif mode != "balanced":
            raise ValueError("Unknown scheduling mode")
        work.charge("ranking ordering poses", len(poses))
        return interleave(groups)
    finally:
        work.counts["ranking time microseconds"] += round((monotonic() - started) * 1_000_000)
