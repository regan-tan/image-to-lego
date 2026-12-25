"""Sparse, unsigned triangle evidence for the offline V8.7 boundary pass."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import product

import numpy as np
from trimesh.triangles import closest_point

from app.conversion.geometry_first_v8 import CELL_MM, ResourceExhausted
from app.conversion.v83_surface import face_normals

TOLERANCE_MM = 1e-8
PAIR_BATCH = 8192
# Centre plus a symmetric set of quarter/three-quarter points in each cell.
SAMPLE_OFFSETS = np.array([(0.5, 0.5, 0.5), *product((0.25, 0.75), repeat=3)])
NEIGHBOR_OFFSETS = np.array(list(product((-1, 0, 1), repeat=3)))


@dataclass(frozen=True, slots=True)
class BoundaryEvidence:
    cells: np.ndarray
    intersecting_triangles: np.ndarray
    face_ids: np.ndarray
    closest_mm: np.ndarray
    distance_mm: np.ndarray
    normals: np.ndarray
    orientation_consistency: np.ndarray
    topology_closed: bool
    operations: int


def _intersects(triangles: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Triangle/box separating axes after the three box-axis AABB checks."""
    shifted = triangles - centers[:, None, :]
    edges = np.roll(shifted, -1, axis=1) - shifted
    axes = np.concatenate(
        (
            np.cross(edges[:, 0], edges[:, 1])[:, None, :],
            np.cross(edges[:, :, None, :], np.eye(3)).reshape(-1, 9, 3),
        ),
        axis=1,
    )
    axes /= np.maximum(np.linalg.norm(axes, axis=2)[..., None], TOLERANCE_MM)
    projections = np.einsum("nvc,nac->nva", shifted, axes)
    radii = np.abs(axes) @ (np.asarray(CELL_MM) / 2)
    return np.asarray(
        (projections.min(axis=1) <= radii + TOLERANCE_MM)
        & (projections.max(axis=1) >= -radii - TOLERANCE_MM)
    ).all(axis=1)


def _intersection_batches(
    triangles: np.ndarray,
    shape: tuple[int, ...],
    nondegenerate: np.ndarray,
    max_operations: int,
) -> tuple[int, Iterator[tuple[np.ndarray, np.ndarray]]]:
    low = np.maximum(0, np.floor((triangles.min(axis=1) - TOLERANCE_MM) / CELL_MM)).astype(int)
    high = np.minimum(
        np.asarray(shape) - 1, np.floor((triangles.max(axis=1) + TOLERANCE_MM) / CELL_MM)
    ).astype(int)
    lengths = np.maximum(0, high - low + 1)
    lengths[~nondegenerate] = 0
    ends = np.cumsum(np.prod(lengths, axis=1))
    operations = int(ends[-1]) if len(ends) else 0
    if operations > max_operations:
        raise ResourceExhausted("Boundary triangle/cell operation limit.")

    def batches() -> Iterator[tuple[np.ndarray, np.ndarray]]:
        for start in range(0, operations, PAIR_BATCH):
            indices = np.arange(start, min(start + PAIR_BATCH, operations))
            faces = np.searchsorted(ends, indices, side="right")
            offset = indices - np.where(faces > 0, ends[faces - 1], 0)
            _, dy, dz = lengths[faces].T
            offsets = np.column_stack((offset // (dy * dz), offset // dz % dy, offset % dz))
            cells = low[faces] + offsets
            intersects = _intersects(triangles[faces], (cells + 0.5) * CELL_MM)
            yield cells[intersects], faces[intersects]

    return operations, batches()


def surface_cells(triangles: np.ndarray, shape: tuple[int, ...], max_operations: int) -> np.ndarray:
    """Mark only cells touched by a non-degenerate source triangle."""
    _, batches = _intersection_batches(
        triangles, shape, face_normals(triangles).any(axis=1), max_operations
    )
    surface = np.zeros(shape, dtype=bool)
    for cells, _ in batches:
        surface[tuple(cells.T)] = True
    return surface


def boundary_evidence(
    triangles: np.ndarray,
    requested: np.ndarray,
    *,
    watertight: bool,
    max_operations: int,
) -> BoundaryEvidence:
    """Bin intersecting triangles once, then sample requested cells in a one-cell halo.

    Samples only claim the closest point among this bounded set. No hit is
    represented by face -1 and NaN coordinates, distance and normal.
    """
    normals = face_normals(triangles)
    operations, batches = _intersection_batches(
        triangles, requested.shape, normals.any(axis=1), max_operations
    )
    bins: dict[tuple[int, ...], list[int]] = {}
    for cells, faces in batches:
        for cell, face in zip(cells.tolist(), faces.tolist(), strict=True):
            bins.setdefault(tuple(cell), []).append(face)

    # Include true crossings missed by the historical centre scanlines.
    cells = np.array(sorted(set(bins) | {tuple(c) for c in np.argwhere(requested).tolist()}))
    cells = cells.reshape(-1, 3)
    counts = np.zeros(len(cells), dtype=np.int32)
    consistency = np.full(len(cells), np.nan)
    face_ids = np.full((len(cells), len(SAMPLE_OFFSETS)), -1, dtype=np.int32)
    distances = np.full(face_ids.shape, np.nan)
    closest = np.full((*face_ids.shape, 3), np.nan)
    local_normals = np.full_like(closest, np.nan)
    # Group by a work budget, avoiding a dense sub-cell grid or unbounded temporaries.
    batch_rows: list[int] = []
    batch_faces: list[list[int]] = []
    pairs = 0

    def sample_batch() -> None:
        if not batch_rows:
            return
        rows = np.repeat(batch_rows, list(map(len, batch_faces)))
        candidate_ids = np.concatenate(batch_faces)
        positions = (cells[rows, None, :] + SAMPLE_OFFSETS) * CELL_MM
        nearest = closest_point(  # type: ignore[no-untyped-call]
            np.repeat(triangles[candidate_ids], len(SAMPLE_OFFSETS), axis=0),
            positions.reshape(-1, 3),
        ).reshape(positions.shape)
        d = np.linalg.norm(positions - nearest, axis=2)
        offset = 0
        for row, ids in zip(batch_rows, batch_faces, strict=True):
            selected = offset + np.argmin(d[offset : offset + len(ids)], axis=0)
            cols = np.arange(len(SAMPLE_OFFSETS))
            face_ids[row] = candidate_ids[selected]
            distances[row] = d[selected, cols]
            closest[row] = nearest[selected, cols]
            local_normals[row] = normals[face_ids[row]]
            offset += len(ids)
        batch_rows.clear()
        batch_faces.clear()

    for row, cell in enumerate(cells):
        own = bins.get(tuple(cell), [])
        counts[row] = len(own)
        operations += len(NEIGHBOR_OFFSETS)
        if operations > max_operations:
            raise ResourceExhausted("Boundary neighborhood operation limit.")
        nearby = sorted(
            {face for neighbor in cell + NEIGHBOR_OFFSETS for face in bins.get(tuple(neighbor), ())}
        )
        if not nearby:
            continue
        work = len(nearby) * len(SAMPLE_OFFSETS)
        operations += work
        if operations > max_operations or work > PAIR_BATCH:
            raise ResourceExhausted("Boundary sub-cell sample operation limit.")
        if pairs + work > PAIR_BATCH:
            sample_batch()
            pairs = 0
        orientation_faces = own or nearby
        consistency[row] = np.linalg.norm(normals[orientation_faces].mean(axis=0))
        batch_rows.append(row)
        batch_faces.append(nearby)
        pairs += work
    sample_batch()
    return BoundaryEvidence(
        cells,
        counts,
        face_ids,
        closest,
        distances,
        local_normals,
        consistency,
        watertight,
        operations,
    )
