"""Sparse, source-triangle evidence and a conservative local plane certificate."""

from dataclasses import dataclass
from itertools import combinations, product
from math import factorial, prod

import numpy as np
from trimesh import Trimesh
from trimesh.triangles import closest_point

from app.conversion.geometry_first_v8 import ResourceExhausted

EPSILON_MM = 1e-7
MIN_INCIDENCE = 0.25
MAX_PAIR_TESTS = 160_000_000
MAX_SOURCE_FACES = 100_000
MAX_LOCAL_FACES = 12_000
MAX_QUERY_POINTS = 80_000
SEARCH_MM = 24.0
DEFECT_MARGIN_MM = 3.2
TOLERANCES_MM = (0.0, 0.8, 1.6, 3.2)


@dataclass(frozen=True, slots=True)
class Limits:
    deviation_mm: float = 0.8
    candidate_volume_mm3: float = 32.0
    region_volume_mm3: float = 48.0
    total_volume_mm3: float = 96.0
    new_excess_rays: int = 0


@dataclass(frozen=True, slots=True)
class Observation:
    state: str
    crossings: int


def corners(box: np.ndarray) -> np.ndarray:
    return np.asarray(list(product(*box.T)))


class Visibility:
    def __init__(self, vertices: np.ndarray, faces: np.ndarray) -> None:
        if not 0 < len(faces) <= MAX_SOURCE_FACES or len(vertices) > 3 * MAX_SOURCE_FACES:
            raise ResourceExhausted("V8.11 source face or vertex ceiling.")
        self.triangles = vertices[faces]
        if not np.isfinite(self.triangles).all():
            raise ValueError("Source triangles must be finite.")
        self.low = self.triangles.min(axis=1)
        self.high = self.triangles.max(axis=1)
        self.edge1 = self.triangles[:, 1] - self.triangles[:, 0]
        self.edge2 = self.triangles[:, 2] - self.triangles[:, 0]
        normal = np.cross(self.edge1, self.edge2)
        self.normals = normal / np.maximum(np.linalg.norm(normal, axis=1)[:, None], EPSILON_MM)
        mesh = Trimesh(vertices=vertices.copy(), faces=faces.copy(), process=False)
        # Weld only the topology index. Queries still use the untouched triangles.
        mesh.merge_vertices()
        edges, counts = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
        defects = np.vstack(
            (
                edges[counts != 2],
                mesh.face_adjacency_edges[
                    np.einsum(
                        "ij,ij->i",
                        self.normals[mesh.face_adjacency[:, 0]],
                        self.normals[mesh.face_adjacency[:, 1]],
                    )
                    < 0
                ],
            )
        )
        # Keep original oriented triangles and examine shared-edge directions too.
        oriented = np.asarray(mesh.edges)
        keys, inverse, counts_oriented = np.unique(
            np.sort(oriented, axis=1), axis=0, return_inverse=True, return_counts=True
        )
        balance = np.bincount(inverse, weights=np.where(oriented[:, 0] < oriented[:, 1], 1, -1))
        defects = np.vstack((defects, keys[(counts_oriented == 2) & (balance != 0)]))
        self.defects = np.asarray(mesh.vertices)[defects]
        self.topology = {
            "boundaryEdges": int((counts == 1).sum()),
            "nonManifoldEdges": int((counts > 2).sum()),
            "defectSegmentsIncludingOrientation": len(defects),
        }
        self.pairs = 0
        self.queries = 0

    def charge(self, count: int) -> None:
        self.pairs += count
        self.queries += 1
        if self.pairs > MAX_PAIR_TESTS or self.queries > MAX_QUERY_POINTS:
            raise ResourceExhausted("V8.11 sparse visibility budget.")

    def neighborhood(self, box: np.ndarray, padding: float = SEARCH_MM) -> "Neighborhood":
        low, high = box
        overlap = (self.high >= low - padding) & (self.low <= high + padding)
        local = np.flatnonzero(overlap.all(axis=1))
        axes = tuple(
            np.flatnonzero(overlap[:, np.arange(3) != axis].all(axis=1)) for axis in range(3)
        )
        if max(map(len, (local, *axes))) > MAX_LOCAL_FACES:
            raise ResourceExhausted("V8.11 local source triangle ceiling.")
        return Neighborhood(self, local, axes)

    def defect_distance(self, point: np.ndarray) -> float:
        self.charge(len(self.defects))
        if not len(self.defects):
            return float("inf")
        start = self.defects[:, 0]
        delta = self.defects[:, 1] - start
        t = np.einsum("ij,ij->i", point - start, delta) / np.maximum(
            np.einsum("ij,ij->i", delta, delta), EPSILON_MM**2
        )
        return float(
            np.linalg.norm(start + delta * np.clip(t, 0, 1)[:, None] - point, axis=1).min()
        )

    def crossings(
        self, point: np.ndarray, direction: np.ndarray, ids: np.ndarray
    ) -> tuple[list[tuple[float, int]], bool]:
        """Intersect the entire line, keeping signed ray parameters and winding."""
        self.charge(len(ids))
        edge1, edge2 = self.edge1[ids], self.edge2[ids]
        cross = np.cross(direction, edge2)
        det = np.einsum("ij,ij->i", edge1, cross)
        valid = abs(det) > EPSILON_MM**2
        inv = np.divide(1, det, out=np.zeros_like(det), where=valid)
        offset = point - self.triangles[ids, 0]
        u = np.einsum("ij,ij->i", offset, cross) * inv
        q = np.cross(offset, edge1)
        v = (q @ direction) * inv
        t = np.einsum("ij,ij->i", edge2, q) * inv
        hit = valid & (u >= -EPSILON_MM) & (v >= -EPSILON_MM) & (u + v <= 1 + EPSILON_MM)
        hits: list[tuple[float, int]] = []
        for k in np.flatnonzero(hit)[np.argsort(t[hit])]:
            distance, cosine = float(t[k]), float(self.normals[ids[k]] @ direction)
            if abs(cosine) < MIN_INCIDENCE:
                return [], True
            sign = 1 if cosine > 0 else -1
            if hits and abs(distance - hits[-1][0]) < EPSILON_MM:
                if sign != hits[-1][1]:
                    return [], True
            else:
                hits.append((distance, sign))
        return hits, False


@dataclass(slots=True)
class Neighborhood:
    source: Visibility
    local: np.ndarray
    axes: tuple[np.ndarray, ...]

    def nearest(
        self, point: np.ndarray, radius: float = SEARCH_MM
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        src = self.source
        src.charge(len(self.local))
        ids = self.local[
            (
                (src.low[self.local] <= point + radius) & (src.high[self.local] >= point - radius)
            ).all(axis=1)
        ]
        closest = (
            closest_point(  # type: ignore[no-untyped-call]
                src.triangles[ids], np.broadcast_to(point, (len(ids), 3))
            )
            if len(ids)
            else np.empty((0, 3))
        )
        return ids, closest, np.linalg.norm(closest - point, axis=1)

    def observe(self, point: np.ndarray) -> tuple[Observation, ...]:
        result = []
        src = self.source
        for axis, direction in enumerate(np.eye(3)):
            ids = self.axes[axis]
            transverse = np.arange(3) != axis
            src.charge(len(ids))
            ids = ids[
                (
                    (src.low[ids][:, transverse] <= point[transverse] + EPSILON_MM)
                    & (src.high[ids][:, transverse] >= point[transverse] - EPSILON_MM)
                ).all(axis=1)
            ]
            hits, ambiguous = src.crossings(point, direction, ids)
            for sign in (1, -1):
                ordered = hits if sign == 1 else hits[::-1]
                if ambiguous:
                    result.append(Observation("ambiguous crossing", 0))
                elif not ordered:
                    result.append(Observation("unobserved no hit", 0))
                else:
                    t, normal = ordered[0]
                    depth = sign * t
                    if normal * sign != -1:
                        state = "ambiguous orientation"
                    elif abs(depth) < EPSILON_MM:
                        state = "observed surface"
                    elif depth > 0:
                        state = "before first surface"
                    else:
                        state = "behind first surface"
                    result.append(Observation(state, len(hits)))
        return tuple(result)

    def planar_patch(self, box: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
        """Certify a locally complete plane in a ball containing the entire box."""
        center = box.mean(axis=0)
        ids, closest, distances = self.nearest(center)
        if not len(ids) or distances.min() > SEARCH_MM:
            return None
        k = int(distances.argmin())
        origin, normal = closest[k], self.source.normals[ids[k]]
        radius = float(np.linalg.norm(corners(box) - origin, axis=1).max()) + DEFECT_MARGIN_MM
        if radius > SEARCH_MM or self.source.defect_distance(origin) <= radius:
            return None
        ids, _, distance = self.source.neighborhood(
            np.stack((origin, origin)), padding=radius + EPSILON_MM
        ).nearest(origin, radius)
        ids = ids[distance <= radius + EPSILON_MM]
        src = self.source
        if not len(ids) or np.any(src.normals[ids] @ normal < 1 - EPSILON_MM):
            return None
        if np.any(abs((src.triangles[ids] - origin) @ normal) > EPSILON_MM):
            return None
        # A non-coplanar neighbouring sheet or an edge in the ball defeats
        # the certificate. Confirm global first visibility from the front.
        tangent = np.cross(normal, np.eye(3)[int(abs(normal).argmin())])
        tangent /= np.linalg.norm(tangent)
        for direction in (normal, normal + tangent / 2, normal - np.cross(normal, tangent) / 2):
            direction = direction / np.linalg.norm(direction)
            hits, ambiguous = src.crossings(origin, direction, np.arange(len(src.triangles)))
            if ambiguous or len(hits) != 2:
                return None
            rear, first = hits
            if abs(first[0]) > EPSILON_MM or first[1] != 1 or rear[1] != -1 or rear[0] >= -radius:
                return None
        return origin, normal


def planar_exterior(box: np.ndarray, origin: np.ndarray, normal: np.ndarray) -> tuple[float, float]:
    """Analytic positive half-space volume of an axis-aligned candidate box."""
    extents = box[1] - box[0]
    weights = np.abs(normal) * extents
    upper = float((np.where(normal > 0, box[1], box[0]) - origin) @ normal)
    if upper <= 0:
        return 0.0, 0.0
    active = [float(w) for w in weights if w > EPSILON_MM]
    # Treat dropped near-zero widths as zero, using the outward box corner.
    if upper >= sum(active):
        return upper, float(np.prod(extents))
    # Inclusion-exclusion removes the portions beyond each integration bound.
    degree = len(active)
    volume_fraction = sum(
        (-1) ** n * max(0.0, upper - sum(subset)) ** degree
        for n in range(degree + 1)
        for subset in combinations(active, n)
    ) / (factorial(degree) * prod(active))
    return upper, float(np.prod(extents) * np.clip(volume_fraction, 0, 1))


def permission(
    patch: tuple[np.ndarray, np.ndarray] | None,
    box: np.ndarray,
    *,
    protected: bool,
    excess_rays: int | None,
    limits: Limits,
    spent_region_mm3: float = 0.0,
    spent_total_mm3: float = 0.0,
) -> tuple[str, float | None, float | None]:
    if protected:
        return "protected space", None, None
    if patch is None:
        return "unresolved source patch", None, None
    origin, normal = patch
    depth, volume = planar_exterior(box, origin, normal)
    if np.min((corners(box) - origin) @ normal) >= -EPSILON_MM:
        return "wholly exterior", depth, volume
    if excess_rays is None or excess_rays > limits.new_excess_rays:
        return "unresolved or new excess rays", depth, volume
    if (
        depth > limits.deviation_mm + EPSILON_MM
        or volume > limits.candidate_volume_mm3 + EPSILON_MM
        or volume + spent_region_mm3 > limits.region_volume_mm3 + EPSILON_MM
        or volume + spent_total_mm3 > limits.total_volume_mm3 + EPSILON_MM
    ):
        return "approximation budget", depth, volume
    return "bounded planar approximation", depth, volume
