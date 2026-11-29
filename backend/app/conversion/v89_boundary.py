"""Candidate-local permission for certified convex source components."""

from dataclasses import dataclass
from itertools import product
from math import prod

import numpy as np
from trimesh import Trimesh
from trimesh.triangles import closest_point

from app.conversion.buildability import _component_sizes
from app.conversion.geometry_first_v8 import ResourceExhausted
from app.conversion.v88_fixture import BUCKET, Box
from app.conversion.v88_pose import MM_PER_LDU, Vector

EPSILON_MM = 1e-8
MAX_CERTIFICATION_TESTS = 1_000_000
MAX_VOLUME_BOXES = 4096
VOLUME_DEPTH = 8
# Frozen before running the bust. An uncertainty interval must fit the cap.
MAX_OUTWARD_MM = 0.6
MAX_EXTERIOR_MM3 = 4.0
MAX_TOTAL_EXTERIOR_MM3 = 8.0
MIN_SOURCE_WIDTH_MM = 1.0


def cell_box(cell: Vector) -> Box:
    x, y, z = (coord * size for coord, size in zip(cell, BUCKET, strict=True))
    a, b, c = BUCKET
    return Box((x, y, z), (x + a, y + b, z + c))


def intrusion_boxes(body: Box, allowed: np.ndarray) -> dict[Vector, Box]:
    result = {}
    for cell in body.buckets():
        if all(0 <= v < n for v, n in zip(cell, allowed.shape, strict=True)) and allowed[cell]:
            continue
        (x, y, z), (a, b, c) = cell_box(cell)
        lo, hi = body
        result[cell] = Box(
            (max(x, lo[0]), max(y, lo[1]), max(z, lo[2])),
            (min(a, hi[0]), min(b, hi[1]), min(c, hi[2])),
        )
    return result


@dataclass(frozen=True, slots=True)
class ConvexBoundary:
    triangles: np.ndarray
    planes: np.ndarray
    offsets: np.ndarray

    def classify(self, points: np.ndarray) -> np.ndarray:
        signed = (points @ self.planes.T - self.offsets).max(axis=1)
        return np.where(signed > EPSILON_MM, 1, np.where(signed < -EPSILON_MM, -1, 0))


def certify(mesh: Trimesh) -> tuple[ConvexBoundary | None, str]:
    """Use the original winding and faces. Never repair or substitute a convex hull."""
    vertices = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.faces)
    work = len(vertices) * len(faces)
    if not work or not np.isfinite(vertices).all():
        return None, "missing or invalid geometry"
    if not mesh.is_watertight:
        return None, "open or non-manifold source"
    if not mesh.is_winding_consistent or mesh.euler_number != 2:
        return None, "ambiguous topology or orientation"
    if work > MAX_CERTIFICATION_TESTS:
        return None, "certificate operation limit"
    if mesh.volume <= EPSILON_MM or not mesh.nondegenerate_faces().all():
        return None, "degenerate or inward mesh"
    adjacency: dict[int, set[int]] = {i: set() for i in range(len(faces))}
    for a, b in mesh.face_adjacency.tolist():
        adjacency[a].add(b)
        adjacency[b].add(a)
    if len(_component_sizes(adjacency)) != 1:
        return None, "ambiguous topology or orientation"
    normals = np.asarray(mesh.face_normals)
    triangles = vertices[faces]
    offsets = np.einsum("ij,ij->i", triangles[:, 0], normals)
    projection = vertices @ normals.T
    if np.any(projection > offsets + EPSILON_MM):
        return None, "nonconvex or self-intersecting evidence"
    if np.any(offsets - projection.min(axis=0) < MIN_SOURCE_WIDTH_MM):
        return None, "thin source"
    return ConvexBoundary(triangles, normals, offsets), "certified closed convex source"


@dataclass(frozen=True, slots=True)
class Permission:
    reason: str
    min_exterior_mm3: float | None = None
    max_exterior_mm3: float | None = None
    maximum_outward_mm: float | None = None
    volume_boxes: int = 0

    @property
    def accepted(self) -> bool:
        return self.reason in {"historical material", "bounded boundary approximation"}


def permission(
    body: Box,
    allowed: np.ndarray,
    boundary: ConvexBoundary | None,
    *,
    openings: np.ndarray,
    hollow: np.ndarray,
    hard_forbidden: np.ndarray | None = None,
    spent_mm3: float = 0.0,
    max_boxes: int = MAX_VOLUME_BOXES,
) -> Permission:
    overlap = intrusion_boxes(body, allowed)
    cells = tuple(body.buckets())
    if any(not all(0 <= v < n for v, n in zip(c, allowed.shape, strict=True)) for c in cells):
        return Permission("out of bounds")
    if any(openings[c] for c in cells):
        return Permission("protected opening")
    if hard_forbidden is not None and any(hard_forbidden[c] for c in cells):
        return Permission("hard-forbidden space")
    if any(hollow[c] for c in cells):
        return Permission("intentional hollow")
    if not overlap:
        return Permission("historical material", 0.0, 0.0, 0.0)
    if boundary is None:
        return Permission("unknown boundary")
    # Each protected clip needs confirmed interior evidence from the original
    # closed source. Nearness to the surface cannot authorize a wholly exterior clip.
    exterior_low = exterior_high = maximum_outward = 0.0
    queries = 0
    for clip in overlap.values():
        low, high = np.asarray(clip) * MM_PER_LDU
        if boundary.classify(np.asarray(list(product(*zip(low, high, strict=True))))).min() >= 0:
            return Permission("hard-forbidden or unresolved boundary side")
    # Once an exception is requested, measure the entire candidate body.
    # An adjacent historically permitted cell must not hide outward excess.
    for clip in (body,):
        lo, hi = np.asarray(clip) * MM_PER_LDU
        corners = np.asarray(list(product(*zip(lo, hi, strict=True))))
        states = boundary.classify(corners)
        if states.max() > 0:
            outside = corners[states > 0]
            triangles = boundary.triangles
            nearest = closest_point(  # type: ignore[no-untyped-call]
                np.tile(triangles, (len(outside), 1, 1)),
                np.repeat(outside, len(triangles), axis=0),
            )
            distances = np.linalg.norm(nearest - np.repeat(outside, len(triangles), axis=0), axis=1)
            maximum_outward = max(
                maximum_outward, float(distances.reshape(len(outside), -1).min(axis=1).max())
            )
        # Distance to a convex solid is convex, so a corner maximum bounds
        # the entire box. Interval arithmetic bounds exterior volume.
        pending = [(lo, hi, 0)]
        while pending:
            low, high, depth = pending.pop()
            queries += 1
            if queries > max_boxes:
                raise ResourceExhausted("Candidate intrusion volume operation limit.")
            center, half = (high + low) / 2, (high - low) / 2
            signed = boundary.planes @ center - boundary.offsets
            radius = np.abs(boundary.planes) @ half
            volume = prod(high - low)
            if np.all(signed + radius <= EPSILON_MM):
                continue
            if np.any(signed - radius > EPSILON_MM):
                exterior_low += volume
                exterior_high += volume
            elif depth == VOLUME_DEPTH:
                exterior_high += volume
            else:
                uncertain = np.abs(signed) <= radius + EPSILON_MM
                axis = int(np.argmax((np.abs(boundary.planes[uncertain]) * half).max(axis=0)))
                left_high, right_low = high.copy(), low.copy()
                left_high[axis] = right_low[axis] = center[axis]
                pending.extend(((low, left_high, depth + 1), (right_low, high, depth + 1)))
    reason = "bounded boundary approximation"
    if maximum_outward > MAX_OUTWARD_MM + EPSILON_MM:
        reason = "outward displacement limit"
    elif exterior_high > MAX_EXTERIOR_MM3 or spent_mm3 + exterior_high > MAX_TOTAL_EXTERIOR_MM3:
        reason = "exterior volume limit"
    return Permission(reason, exterior_low, exterior_high, maximum_outward, queries)
