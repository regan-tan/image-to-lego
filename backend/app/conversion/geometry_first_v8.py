"""Physical scaling and bounded scanline classification for offline V8."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum
from math import isfinite
from struct import unpack_from
from typing import cast

import numpy as np
import trimesh

from app.conversion import core
from app.conversion.buildability import _component_sizes
from app.conversion.v8_appearance import (
    SceneAppearance,
    SourceAppearance,
    load_scene_appearance,
    load_source_appearance,
)

ALGORITHM_VERSION = "geometry-first-v8"
CELL_MM = (core.STUD_WIDTH_MM, core.STUD_WIDTH_MM, core.PLATE_HEIGHT_MM)
DEFAULT_MAX_GRID_CELLS = 1_000_000
DEFAULT_MAX_SAMPLING_WORK = 6_000_000
MAX_SOURCE_VERTICES = 300_000
SCAN_BATCH_TRIANGLES = 256
MAX_SCAN_BATCH_TESTS = 65_536
# Shift sample lines off common vertex/edge ties while keeping them at cell centers.
RAY_CENTER = (0.50000013, 0.50000029, 0.50000041)
GRID_ROUNDING_TOLERANCE = 1e-8


class ResourceExhausted(core.ConversionError):
    """A V8 run reached a configured work or memory bound."""


class CellClass(IntEnum):
    EXTERIOR = 0
    INTERIOR = 1
    INFERRED = 2
    UNCERTAIN = 3


@dataclass(frozen=True, slots=True)
class SourceGeometry:
    vertices_mm: np.ndarray
    faces: np.ndarray
    scan_faces: np.ndarray
    grid: core.GridSize
    watertight: bool
    metadata: dict[str, object]
    appearance: SourceAppearance | None = None
    surface_appearance: SceneAppearance | None = None


@dataclass(frozen=True, slots=True)
class SourceVolume:
    classes: np.ndarray
    target: np.ndarray
    observed_surface: np.ndarray
    sampling_work: int
    unanimous_interior_cells: int
    unanimous_interior: np.ndarray | None = None


def prepare_source(
    source: bytes,
    *,
    up_axis: core.Axis = core.Axis.Y,
    width_studs: int | None = None,
    width_mm: float | None = None,
    grid: core.GridSize | None = None,
    max_grid_cells: int = DEFAULT_MAX_GRID_CELLS,
    max_triangles: int = core.MAX_TRIANGLE_COUNT,
    max_vertices: int = MAX_SOURCE_VERTICES,
    source_color: bool = False,
    surface_color: bool = False,
    fit_grid: Callable[[core.GridSize], bool] | None = None,
) -> SourceGeometry:
    """Scale once, optionally fitting an integer width to caller-specific grid bounds."""
    if sum(option is not None for option in (width_studs, width_mm, grid)) != 1:
        raise core.ConversionError("Choose exactly one physical width or explicit grid.")
    if max_grid_cells <= 0:
        raise core.ConversionError("Grid cell limit must be positive.")
    if len(source) > core.MAX_INPUT_BYTES:
        raise ResourceExhausted("Input GLB exceeds the byte limit.")
    if _requires_draco(source):
        raise core.ConversionError("GLB requires unsupported Draco mesh compression.")
    scene = core._load_scene(source)
    mesh = core._flatten_scene(scene, merge_visuals=False)
    if len(mesh.vertices) > max_vertices:
        raise ResourceExhausted("Input GLB exceeds the vertex limit.")
    if len(mesh.faces) > max_triangles:
        raise ResourceExhausted("Input GLB exceeds the triangle limit.")
    appearance = load_source_appearance(source, mesh) if source_color else None
    surface_appearance = (
        load_scene_appearance(source, scene, mesh, appearance) if surface_color else None
    )
    del scene
    raw_vertices = np.asarray(mesh.vertices)
    vertices = np.asarray(core._normalize_vertices(raw_vertices.tolist(), up_axis))
    extents = vertices.max(axis=0)
    if fit_grid is not None:
        if width_studs is None or not 1 <= width_studs <= max_grid_cells:
            raise core.ConversionError("Grid fitting requires a valid maximum width in studs.")
        for candidate in range(width_studs, 0, -1):
            scale = float(candidate * CELL_MM[0] / extents[0])
            cells = extents * scale / CELL_MM
            if not np.all(np.isfinite(cells)) or np.any(cells > max_grid_cells):
                continue
            fitted = _grid_for_extents(cells)
            if fitted.cell_count <= max_grid_cells and fit_grid(fitted):
                width_studs = candidate
                break
        else:
            raise ResourceExhausted("No width fits the source grid and footprint limits.")
    if grid is not None:
        dimensions = (grid.width_studs, grid.depth_studs, grid.height_plates)
        if min(dimensions) <= 0:
            raise core.ConversionError("Grid dimensions must be positive.")
        if grid.cell_count > max_grid_cells:
            raise ResourceExhausted("Requested grid exceeds the grid cell limit.")
        scale = float(np.min(np.asarray(dimensions) * CELL_MM / extents))
    else:
        if width_studs is not None and width_studs > max_grid_cells:
            raise ResourceExhausted("Physical width exceeds the grid cell limit.")
        physical_width = width_mm if width_mm is not None else (width_studs or 0) * CELL_MM[0]
        if not isfinite(physical_width) or physical_width <= 0:
            raise core.ConversionError("Physical width must be finite and positive.")
        scale = float(physical_width / extents[0])
    scaled_extents = extents * scale
    extents_cells = scaled_extents / CELL_MM
    if not np.all(np.isfinite(extents_cells)) or np.any(extents_cells > max_grid_cells):
        raise ResourceExhausted("Physical scale exceeds the grid cell limit.")
    if grid is None:
        grid = _grid_for_extents(extents_cells)
    if grid.cell_count > max_grid_cells:
        raise ResourceExhausted(
            f"Requested grid has {grid.cell_count:,} cells. The cell limit is {max_grid_cells:,}."
        )

    # Weld only for topology inspection. Keep mesh vertex/UV indices and geometry for evaluation.
    topology = mesh.copy()
    topology.merge_vertices(merge_tex=True, merge_norm=True)
    keep_non_degenerate = topology.nondegenerate_faces()
    keep_unique = topology.unique_faces()
    keep = keep_non_degenerate & keep_unique
    topology_metadata = _topology_summary(topology, keep)
    visual = mesh.visual
    material = getattr(visual, "material", None)
    material_images = (
        getattr(material, "image", None),
        getattr(material, "baseColorTexture", None),
    )
    return SourceGeometry(
        vertices_mm=vertices * scale,
        faces=np.asarray(mesh.faces),
        scan_faces=np.asarray(mesh.faces)[keep],
        grid=grid,
        watertight=bool(topology_metadata["watertight"]),
        appearance=appearance,
        surface_appearance=surface_appearance,
        metadata={
            "vertices": len(vertices),
            "triangles": len(mesh.faces),
            "scanTriangles": int(np.count_nonzero(keep)),
            "sourceExtentsInOrientedUnits": extents.tolist(),
            "sourceAspectRatioToWidth": (extents / extents[0]).tolist(),
            "verticesMmExtents": scaled_extents.tolist(),
            "mmPerSourceUnit": scale,
            "upAxis": up_axis.value,
            "visualKind": visual.kind if visual is not None else None,
            "hasMaterial": material is not None,
            "hasBaseColorTexture": any(image is not None for image in material_images),
            "topology": {
                **topology_metadata,
                "verticesAfterTopologyWeld": len(topology.vertices),
                "degenerateFaces": int(np.count_nonzero(~keep_non_degenerate)),
                "duplicateFaces": int(np.count_nonzero(~keep_unique)),
                "selfIntersections": "not evaluated",
            },
        },
    )


def _requires_draco(source: bytes) -> bool:
    if len(source) < 20 or source[:4] != b"glTF":
        return False
    length, kind = unpack_from("<I4s", source, 12)
    if kind != b"JSON" or length > len(source) - 20:
        return False
    try:
        header = json.loads(source[20 : 20 + length])
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        return False  # The regular mesh loader reports malformed GLBs.
    required = header.get("extensionsRequired") if isinstance(header, dict) else None
    return isinstance(required, list) and "KHR_draco_mesh_compression" in required


def _grid_for_extents(extents_cells: np.ndarray) -> core.GridSize:
    return core.GridSize(
        *(max(1, int(size)) for size in np.ceil(extents_cells - GRID_ROUNDING_TOLERANCE))
    )


def _topology_summary(mesh: trimesh.Trimesh, keep: np.ndarray) -> dict[str, object]:
    mesh.update_faces(keep)
    if not len(mesh.faces):
        raise core.ConversionError("GLB has no distinct non-degenerate triangles.")
    # sorted edge multiplicity reveals openings/nonmanifold edges even without SciPy
    _, multiplicities = np.unique(mesh.edges_sorted, return_counts=True, axis=0)
    adjacency: dict[int, set[int]] = {index: set() for index in range(len(mesh.faces))}
    for left, right in mesh.face_adjacency.tolist():
        adjacency[left].add(right)
        adjacency[right].add(left)
    return {
        "watertight": bool(mesh.is_watertight),
        "windingConsistent": bool(mesh.is_winding_consistent),
        "boundaryEdges": int(np.count_nonzero(multiplicities == 1)),
        "nonManifoldEdges": int(np.count_nonzero(multiplicities > 2)),
        "componentTriangleCounts": sorted(_component_sizes(adjacency), reverse=True),
    }


def classify_volume(
    source: SourceGeometry, max_sampling_work: int = DEFAULT_MAX_SAMPLING_WORK
) -> SourceVolume:
    if max_sampling_work <= 0:
        raise core.ConversionError("Sampling work limit must be positive.")
    if 3 * source.grid.cell_count > max_sampling_work:
        raise ResourceExhausted("Grid center votes exceed the sampling work limit.")
    shape = (source.grid.width_studs, source.grid.depth_studs, source.grid.height_plates)
    triangles = (source.vertices_mm / CELL_MM)[source.scan_faces]
    inside = np.zeros(shape, dtype=np.uint8)
    outside = np.zeros_like(inside)
    surface = np.zeros(shape, dtype=bool)
    thin = np.zeros_like(surface)
    sampling_work = 0
    for axis in range(3):
        tests, hits, lines = _scan_hits(triangles, shape, axis, max_sampling_work - sampling_work)
        sampling_work += tests
        sampling_work += _accumulate_scan(
            hits, lines, axis, inside, outside, surface, thin, max_sampling_work - sampling_work
        )

    # An odd crossing count abstains. On open meshes disagreement remains unknown.
    selected = (inside >= 2) & ((outside == 0) | source.watertight)
    exterior = (outside >= 2) & (inside == 0)
    classes = np.full(shape, CellClass.UNCERTAIN, dtype=np.uint8)
    classes[exterior] = CellClass.EXTERIOR
    classes[selected] = CellClass.INTERIOR if source.watertight else CellClass.INFERRED
    # Surface hits are separate. A sampled boundary cell can have an interior or exterior center.
    # Keep genuinely sub-cell intervals even if the central sample misses them.
    target = selected | thin
    unanimous = inside == 3
    return SourceVolume(
        classes, target, surface, sampling_work, int(np.count_nonzero(unanimous)), unanimous
    )


def _scan_axes(axis: int) -> tuple[int, int]:
    return (axis + 1) % 3, (axis + 2) % 3


def _scan_hits(
    triangles: np.ndarray, shape: tuple[int, int, int], axis: int, budget: int
) -> tuple[int, np.ndarray, np.ndarray]:
    u, v = _scan_axes(axis)
    axes = [u, v]
    raster_shape = np.asarray([shape[u], shape[v]])
    offsets = np.asarray([RAY_CENTER[u], RAY_CENTER[v]])
    projected = triangles[:, :, axes]
    first_edge = projected[:, 1] - projected[:, 0]
    second_edge = projected[:, 2] - projected[:, 0]
    det = first_edge[:, 0] * second_edge[:, 1] - first_edge[:, 1] * second_edge[:, 0]
    start = np.maximum(0, np.ceil(projected.min(axis=1) - offsets)).astype(np.int64)
    end = np.minimum(raster_shape, np.floor(projected.max(axis=1) - offsets) + 1).astype(np.int64)
    spans = np.maximum(end - start, 0)
    counts = spans.prod(axis=1)
    counts[np.abs(det) <= GRID_ROUNDING_TOLERANCE] = 0
    work = int(counts.sum())
    if work > budget:
        raise ResourceExhausted("Projected triangle/scanline tests exceed the sampling work limit.")

    hit_batches = []
    line_batches = []
    # Use only bounded vector batches even for triangles that span the entire raster.
    active = np.flatnonzero(counts)
    for batch in np.array_split(
        active, max(1, (len(active) + SCAN_BATCH_TRIANGLES - 1) // SCAN_BATCH_TRIANGLES)
    ):
        if not len(batch):
            continue
        cumulative = np.cumsum(counts[batch])
        for offset in range(0, int(cumulative[-1]), MAX_SCAN_BATCH_TESTS):
            flat = np.arange(offset, min(offset + MAX_SCAN_BATCH_TESTS, cumulative[-1]))
            row = np.searchsorted(cumulative, flat, side="right")
            triangle = batch[row]
            local = flat - (cumulative - counts[batch])[row]
            x = start[triangle, 0] + local // spans[triangle, 1]
            y = start[triangle, 1] + local % spans[triangle, 1]
            sample = np.column_stack((x, y)) + offsets - projected[triangle, 0]
            edge1, edge2 = first_edge[triangle], second_edge[triangle]
            b = (sample[:, 0] * edge2[:, 1] - sample[:, 1] * edge2[:, 0]) / det[triangle]
            c = (edge1[:, 0] * sample[:, 1] - edge1[:, 1] * sample[:, 0]) / det[triangle]
            hit = (b >= 0) & (c >= 0) & (b + c <= 1)
            triangle = triangle[hit]
            line_batches.append((x[hit] * shape[v] + y[hit]).astype(np.int32))
            ray = triangles[triangle, :, axis]
            hit_batches.append(
                ray[:, 0] + b[hit] * (ray[:, 1] - ray[:, 0]) + c[hit] * (ray[:, 2] - ray[:, 0])
            )
    if not hit_batches:
        return work, np.empty(0), np.empty(0, dtype=np.int32)
    return work, np.concatenate(hit_batches), np.concatenate(line_batches)


def _accumulate_scan(
    hits: np.ndarray,
    lines: np.ndarray,
    axis: int,
    inside: np.ndarray,
    outside: np.ndarray,
    surface: np.ndarray,
    thin: np.ndarray,
    budget: int,
) -> int:
    if inside.size + len(hits) > budget:
        raise ResourceExhausted("Scanline classification exceeds the sampling work limit.")
    # Orient the temporary matrices as (u, v, depth), then restore grid axes.
    u, v = _scan_axes(axis)
    length = inside.shape[axis]
    count = inside.shape[u] * inside.shape[v]
    dims = (inside.shape[u], inside.shape[v], length)
    order = (u, v, axis)
    sort = np.lexsort((hits, lines))
    hits, lines = hits[sort], lines[sort]
    distinct = np.ones(len(lines), dtype=bool)
    distinct[1:] = (lines[1:] != lines[:-1]) | (np.diff(hits) > GRID_ROUNDING_TOLERANCE)
    hits, lines = hits[distinct], lines[distinct]
    start = np.searchsorted(lines, np.arange(count + 1))
    valid = np.diff(start) % 2 == 0
    # A difference array turns all intervals into center votes with one prefix sum.
    changes = np.zeros((count, length + 1), dtype=np.int32)
    row = np.arange(len(lines)) - start[lines]
    entry = (row % 2 == 0) & valid[lines]
    interval_lines = lines[entry]
    lows, highs = hits[entry], hits[np.flatnonzero(entry) + 1]
    center_lo = np.clip(np.ceil(lows - RAY_CENTER[axis]).astype(int), 0, length)
    center_hi = np.clip(np.ceil(highs - RAY_CENTER[axis]).astype(int), 0, length)
    np.add.at(changes, (interval_lines, center_lo), 1)
    np.add.at(changes, (interval_lines, center_hi), -1)
    votes = cast(np.ndarray, np.cumsum(changes[:, :-1], axis=1, dtype=np.int32) > 0)
    inside.transpose(order)[:] += votes.reshape(dims)
    outside.transpose(order)[:] += (valid[:, None] & ~votes).reshape(dims)

    surface.transpose(order)[
        lines // dims[1], lines % dims[1], np.clip(np.floor(hits).astype(int), 0, length - 1)
    ] = True
    low_cell = np.floor(lows + GRID_ROUNDING_TOLERANCE).astype(int)
    high_cell = np.floor(highs - GRID_ROUNDING_TOLERANCE).astype(int)
    subcell = (
        (center_lo == center_hi) & (low_cell == high_cell) & (low_cell >= 0) & (low_cell < length)
    )
    subcell_lines = interval_lines[subcell]
    thin.transpose(order)[subcell_lines // dims[1], subcell_lines % dims[1], low_cell[subcell]] = (
        True
    )
    return inside.size + len(sort)
