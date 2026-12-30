"""Resolution, ground, colour and visual inspection of a fixed V8 assembly."""

from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, cast

import numpy as np
import trimesh
from PIL import Image, ImageDraw

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR, nearest_available_color
from app.conversion.geometry_first_v8 import CELL_MM, ResourceExhausted, SourceGeometry
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, visual_offset
from app.conversion.part_geometry import load_part_geometry
from app.conversion.v8_appearance import srgb_to_linear
from app.conversion.v8_outputs import (
    QUAD_TRIANGLES,
    QUADS,
    canonical_ldraw_export,
    placement_triangles_mm,
)
from app.conversion.v8_visuals import (
    DEPTH_SIZE,
    OPPOSITE_SIDE,
    PREVIEW_SIZE,
    VISUAL_VIEWS,
    camera_for,
    compare_depth,
    frame_lighting,
    rasterize,
    shade,
)
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY

REGION_COUNT = 8
MAX_COLOR_DEPTH_DELTA_MM = float(np.linalg.norm(CELL_MM)) * 1.5
COLOR_BOUNDARY_RGB_SPAN = 64
LABEL_HEIGHT = 26
SOURCE_GRAY = np.array((166, 171, 180))
LEGO_GRAY = np.array(COLORS_BY_KEY[DEFAULT_COLOR].rgb)
V83_RECTANGULAR_ASSETS = {"3004", "3005", "3024", "3622", "3623", "3710"}


@dataclass(frozen=True, slots=True)
class AssemblySurface:
    triangles: np.ndarray
    part_indices: np.ndarray
    representations: list[str]
    exterior: np.ndarray


def assembly_surface(
    placements: tuple[core.BrickPlacement, ...],
    occupancy: np.ndarray,
    max_triangles: int,
    *,
    refined: bool = False,
    preferred: np.ndarray | None = None,
) -> AssemblySurface:
    hulls = {}
    if refined:
        from app.conversion.v83_mechanics import body_triangles

        hulls = {
            part_id: body_triangles(part_id)
            for part_id in {
                p.brick_type.part_id for p in placements if p.brick_type.shape != "rectangular"
            }
        }
    reserved = [
        len(hulls[p.brick_type.part_id]) if p.brick_type.part_id in hulls else 12
        for p in placements
    ]
    remaining = max_triangles - sum(reserved)
    if remaining < 0:
        raise ResourceExhausted("Nominal part bodies exceed the preview triangle limit.")
    exposed = np.zeros_like(occupancy)
    padded = np.pad(occupancy, 1)
    for axis in range(3):
        for step in (-1, 1):
            start = [1, 1, 1]
            start[axis] += step
            neighbor = tuple(
                slice(lo, lo + length) for lo, length in zip(start, occupancy.shape, strict=True)
            )
            exposed |= occupancy & ~padded[neighbor]

    assets = {}
    parts = (
        structural_parts()
        if not refined
        else tuple({placement.brick_type for placement in placements})
    )
    for part in parts:
        if not refined and part.part_id in V83_RECTANGULAR_ASSETS:
            continue
        asset = load_part_geometry(part.part_id)
        if asset is not None:
            vertices = np.asarray(asset.positions).reshape(-1, 3)[np.asarray(asset.indices)]
            assets[part.part_id] = (vertices + visual_offset(part.part_id)).reshape(-1, 3, 3)
    exterior = np.zeros(len(placements), dtype=bool)
    for index, placement in enumerate(placements):
        part = placement.brick_type
        dx, dy = part.length_studs, part.width_studs
        if placement.orientation_degrees % 180:
            dx, dy = dy, dx
        pos = placement.position
        exterior[index] = exposed[
            pos.x : pos.x + dx, pos.y : pos.y + dy, pos.z : pos.z + part.height_plates
        ].any()

    # Spend the visual-mesh budget on exposed parts first. Within each group prefer
    # smaller meshes so more placements can show real geometry without exceeding the cap.
    asset_sizes = {part_id: len(triangles) for part_id, triangles in assets.items()}
    order = sorted(
        range(len(placements)),
        key=lambda idx: (
            preferred is not None and not preferred[idx],
            not exterior[idx],
            placements[idx].brick_type.shape == "rectangular" if refined else False,
            asset_sizes.get(placements[idx].brick_type.part_id, max_triangles),
        ),
    )
    representations = ["nominal proxy: no checked-in asset"] * len(placements)
    meshes = {}
    for index in order:
        asset = assets.get(placements[index].brick_type.part_id)
        if asset is None:
            continue
        upgrade = len(asset) - reserved[index]
        if upgrade > remaining:
            representations[index] = "nominal proxy: triangle budget"
            continue
        remaining -= upgrade
        representations[index] = "LDraw"
        meshes[index] = asset
    batches = []
    owners = []
    box = np.asarray(QUADS)[:, QUAD_TRIANGLES, :].reshape(-1, 3, 3)
    for index, placement in enumerate(placements):
        part = placement.brick_type
        local = meshes.get(index)
        if local is None:
            local = box * (part.length_studs, part.width_studs, part.height_plates)
            if part.part_id in hulls:
                local = hulls[part.part_id]
                representations[index] = "reviewed nonrectangular body hull"
        batches.append(placement_triangles_mm(placement, local))
        owners.append(np.full(len(local), index, dtype=np.int32))
    return AssemblySurface(
        np.concatenate(batches) if batches else np.empty((0, 3, 3)),
        np.concatenate(owners) if owners else np.empty(0, dtype=np.int32),
        representations,
        exterior,
    )


def resolution_diagnostics(
    source: SourceGeometry,
    target: np.ndarray,
    occupied: np.ndarray,
    roi_cells: tuple[int, ...] | None,
) -> dict[str, object]:
    shape = np.asarray(target.shape)
    full = np.array(((0, 0, 0), shape))
    triangles = source.vertices_mm[source.faces]
    if roi_cells is not None:
        roi = np.asarray(roi_cells).reshape(2, 3)
        if (roi[0] < 0).any() or (roi[1] > shape).any() or (roi[0] >= roi[1]).any():
            raise core.ConversionError(
                "ROI bounds must be increasing and within the selected grid."
            )
    else:
        roi = None
    region_edges = np.unique(np.linspace(0, shape[2], REGION_COUNT + 1).astype(int))
    regions = []
    for low, high in zip(region_edges[:-1], region_edges[1:], strict=True):
        box = full.copy()
        box[:, 2] = low, high
        regions.append(_region_diagnostics(triangles, target, occupied, box))
    return {
        "axisOrder": ["x studs", "y studs", "z plates"],
        "boundsConvention": "min inclusive, max exclusive for occupied cells; physical clip planes",
        "cellMm": CELL_MM,
        "gridCells": shape.tolist(),
        "gridMm": (shape * CELL_MM).tolist(),
        "full": _region_diagnostics(triangles, target, occupied, full),
        "verticalRegions": regions,
        "roi": _region_diagnostics(triangles, target, occupied, roi) if roi is not None else None,
    }


def _region_diagnostics(
    triangles: np.ndarray, target: np.ndarray, occupied: np.ndarray, bounds: np.ndarray
) -> dict[str, object]:
    bounds_mm = bounds * CELL_MM
    section = tuple(slice(int(lo), int(hi)) for lo, hi in bounds.T)
    return {
        "boundsCells": bounds.tolist(),
        "boundsMm": bounds_mm.tolist(),
        "sourceSurface": _source_bounds(triangles, bounds_mm),
        "target": _occupied_bounds(np.argwhere(target[section]) + bounds[0]),
        "assembly": _occupied_bounds(np.argwhere(occupied[section]) + bounds[0]),
    }


def _occupied_bounds(cells: np.ndarray) -> dict[str, object]:
    if not len(cells):
        return {"cellCount": 0, "boundsCells": None, "dimensionsCells": None, "dimensionsMm": None}
    low, high = cells.min(axis=0), cells.max(axis=0) + 1
    dimensions = high - low
    return {
        "cellCount": len(cells),
        "boundsCells": [low.tolist(), high.tolist()],
        "boundsMm": [(low * CELL_MM).tolist(), (high * CELL_MM).tolist()],
        "dimensionsCells": dimensions.tolist(),
        "dimensionsMm": (dimensions * CELL_MM).tolist(),
    }


def _source_bounds(triangles: np.ndarray, bounds: np.ndarray) -> dict[str, object]:
    # Clip only faces crossing the six region planes. Vertex-only bounds miss edge crossings.
    low, high = triangles.min(axis=1), triangles.max(axis=1)
    intersecting = (high >= bounds[0]).all(axis=1) & (low <= bounds[1]).all(axis=1)
    inside = (low >= bounds[0]).all(axis=1) & (high <= bounds[1]).all(axis=1)
    points = [triangles[inside].reshape(-1, 3)]
    for face in triangles[intersecting & ~inside]:
        polygon = face
        for axis in range(3):
            polygon = _clip_polygon(polygon, axis, bounds[0, axis], 1)
            polygon = _clip_polygon(polygon, axis, bounds[1, axis], -1)
        if len(polygon):
            points.append(polygon)
    vertices = np.concatenate(points)
    if not len(vertices):
        return {"boundsMm": None, "dimensionsMm": None, "equivalentCells": None}
    low, high = vertices.min(axis=0), vertices.max(axis=0)
    return {
        "boundsMm": [low.tolist(), high.tolist()],
        "dimensionsMm": (high - low).tolist(),
        "equivalentCells": ((high - low) / CELL_MM).tolist(),
    }


def _clip_polygon(polygon: np.ndarray, axis: int, plane: float, sign: int) -> np.ndarray:
    retained = []
    for previous, current in zip(np.roll(polygon, 1, axis=0), polygon, strict=True):
        a, b = (previous[axis] - plane) * sign, (current[axis] - plane) * sign
        if (a >= 0) != (b >= 0):
            retained.append(previous + (current - previous) * (a / (a - b)))
        if b >= 0:
            retained.append(current)
    return np.asarray(retained).reshape(-1, 3)


def ground_diagnostics(
    triangles: np.ndarray, target: np.ndarray, occupied: np.ndarray, bounds_mm: np.ndarray
) -> dict[str, object]:
    # A one-plate slab is an observation window, not an automatic removal criterion.
    near = (triangles[..., 2] <= CELL_MM[2]).all(axis=1)
    sheet = triangles[near]
    if not len(sheet):
        return {"policy": "preserve supplied geometry", "nearGroundTriangles": 0}
    # Shared undirected edges after matching UV seam vertices in the physical frame.
    _, vertex_ids = np.unique(triangles.reshape(-1, 3).round(7), axis=0, return_inverse=True)
    faces = vertex_ids.reshape(-1, 3)
    edges = np.sort(faces[:, ((0, 1), (1, 2), (2, 0))], axis=2).reshape(-1, 2)
    _, edge_ids = np.unique(edges, axis=0, return_inverse=True)
    rows = edge_ids.reshape(-1, 3)
    interfaces = np.intersect1d(rows[near], rows[~near])
    camera = camera_for(bounds_mm, VISUAL_VIEWS["top"], DEPTH_SIZE)
    sheet_pixels = rasterize(sheet, camera).visible
    # Measure retention at sheet pixel centers, independent of the full top silhouette.
    y, x = np.nonzero(sheet_pixels)
    center_pixel = (camera.size - 1) / 2
    x = np.floor(((x - center_pixel) / camera.pixels_per_mm + camera.center[0]) / CELL_MM[0])
    y = np.floor(((center_pixel - y) / camera.pixels_per_mm + camera.center[1]) / CELL_MM[1])
    x, y = x.astype(int), y.astype(int)
    valid = (x >= 0) & (x < target.shape[0]) & (y >= 0) & (y < target.shape[1])
    return {
        "policy": "preserve supplied geometry",
        "groundSlabMm": [0, CELL_MM[2]],
        "nearGroundTriangles": len(sheet),
        "nearGroundBoundsMm": [
            sheet.min(axis=(0, 1)).tolist(),
            sheet.max(axis=(0, 1)).tolist(),
        ],
        "sharedEdgesWithTrianglesOutsideSlab": len(interfaces),
        "topProjectedSlabPixelsInGrid": int(np.count_nonzero(valid)),
        "overTargetGroundLayerPixels": int(np.count_nonzero(target[x[valid], y[valid], 0])),
        "overAssemblyGroundLayerPixels": int(np.count_nonzero(occupied[x[valid], y[valid], 0])),
    }


def inspect_assembly(
    output: Path,
    source: SourceGeometry,
    nominal: np.ndarray,
    surface: AssemblySurface,
    placements: tuple[core.BrickPlacement, ...],
    bounds_mm: np.ndarray,
    roi_mm: np.ndarray | None,
    status: str,
) -> tuple[tuple[core.BrickPlacement, ...], dict[str, object], dict[str, object]]:
    source_triangles = source.vertices_mm[source.faces]
    depth: dict[str, object] = {}
    color_samples = []
    visible = np.zeros(len(placements), dtype=bool)
    for region, bounds in (("full", bounds_mm), ("roi", roi_mm)):
        if bounds is None:
            continue
        measurements = {}
        for view, axes in {**VISUAL_VIEWS, "opposite-side": OPPOSITE_SIDE}.items():
            if view == "perspective":
                continue
            camera = camera_for(bounds, axes, DEPTH_SIZE, clip=region == "roi")
            original = rasterize(source_triangles, camera)
            measured = rasterize(nominal, camera)
            measurements[view] = {
                "pixelsPerMm": camera.pixels_per_mm,
                **compare_depth(original, measured),
            }
            if region == "full" and source.appearance is not None:
                lego = rasterize(surface.triangles, camera)
                shared = original.visible & lego.visible
                match = shared.copy()
                match[shared] = (
                    np.abs(original.depth[shared] - lego.depth[shared]) <= MAX_COLOR_DEPTH_DELTA_MM
                )
                visible[surface.part_indices[lego.face[lego.visible]]] = True
                rgb = source.appearance.sample(
                    original.face[match], original.weights[match[original.visible]]
                )
                if rgb is not None and len(rgb):
                    color_samples.append((surface.part_indices[lego.face[match]], rgb))
        depth[region] = measurements
    colored, color_diagnostics = _assign_colors(placements, source, surface, visible, color_samples)
    _save_shaded(output, source, surface, colored, bounds_mm, roi_mm, status)
    if placements:
        _save_visual_glb(output, surface, colored, status)
    return (
        colored,
        {
            "version": "v8.2-orthographic-first-surface-v1",
            "reference": "original mesh; LEGO exposed nominal occupied-cell envelope",
            "alignment": "shared world-space camera and scale; no registration; ROI clips both",
            "framePixels": DEPTH_SIZE,
            "views": depth,
        },
        color_diagnostics,
    )


def _assign_colors(
    placements: tuple[core.BrickPlacement, ...],
    source: SourceGeometry,
    surface: AssemblySurface,
    visible: np.ndarray,
    samples: list[tuple[np.ndarray, np.ndarray]],
) -> tuple[tuple[core.BrickPlacement, ...], dict[str, object]]:
    if source.appearance is None:
        return placements, {"mode": "monochromatic"}
    colored = list(placements)
    per_part = np.zeros(len(placements), dtype=int)
    boundaries = []
    if samples:
        owners = np.concatenate([owner for owner, _ in samples])
        rgb = np.concatenate([rgb for _, rgb in samples])
        order = np.argsort(owners, kind="stable")
        starts = np.searchsorted(owners[order], np.arange(len(placements) + 1))
        for index in np.flatnonzero(np.diff(starts)):
            values = rgb[order[starts[index] : starts[index + 1]]]
            per_part[index] = len(values)
            red, green, blue = (int(value) for value in np.rint(np.median(values, axis=0)))
            color = nearest_available_color(
                placements[index].brick_type.verified_color_ids, (red, green, blue)
            )
            colored[index] = replace(placements[index], color=color.key)
            low, high = np.percentile(values, (10, 90), axis=0)
            if np.max(high - low) >= COLOR_BOUNDARY_RGB_SPAN:
                boundaries.append(int(index))
    return tuple(colored), {
        "mode": "source",
        "sourceMaterialStatus": source.appearance.status,
        "sampler": "nearest or bilinear as magFilter specifies; no mipmapping",
        "maximumDepthDifferenceMm": MAX_COLOR_DEPTH_DELTA_MM,
        "representativeColor": "channel median of aligned unlit sRGB samples; nearest verified Lab",
        "sampleCount": int(per_part.sum()),
        "matchedParts": int(np.count_nonzero(per_part)),
        "fallbackVisibleParts": int(np.count_nonzero(visible & (per_part == 0))),
        "exposedPartsOutsideSampledViews": int(np.count_nonzero(surface.exterior & ~visible)),
        "interiorNominalParts": int(np.count_nonzero(~surface.exterior)),
        "boundaryThresholdRgb": COLOR_BOUNDARY_RGB_SPAN,
        "boundaryPlacementIndices": boundaries,
        "sampleCountByPlacementIndex": per_part.tolist(),
        "colourUsage": dict(Counter(part.color for part in colored)),
        "verifiedColorIdsByPart": {
            part_id: colors
            for part_id, colors in sorted(
                {
                    p.brick_type.part_id: sorted(p.brick_type.verified_color_ids)
                    for p in placements
                }.items()
            )
        },
    }


def _save_shaded(
    output: Path,
    source: SourceGeometry,
    surface: AssemblySurface,
    colored: tuple[core.BrickPlacement, ...],
    bounds_mm: np.ndarray,
    roi_mm: np.ndarray | None,
    status: str,
) -> None:
    source_triangles = source.vertices_mm[source.faces]
    colored_faces = np.array(
        [REFINEMENT_COLORS_BY_KEY[part.color].rgb for part in colored]
    ).reshape(-1, 3)
    colored_faces = colored_faces[surface.part_indices]
    use_color = source.appearance is not None
    labels = [
        ("source", "Source / shaded geometry"),
        ("lego", f"LEGO {status} / LDraw and nominal proxies"),
    ]
    if use_color:
        labels.extend(
            (
                ("source-color", "Source / shaded base colour"),
                ("lego-color", f"LEGO {status} / verified colour, mixed geometry"),
            )
        )
    for region, bounds in (("", bounds_mm), ("roi-", roi_mm)):
        if bounds is None:
            continue
        # Individual 800 px images remain available. The contact sheet uses half size.
        tile = PREVIEW_SIZE // 2
        sheet = Image.new("RGB", (tile * len(VISUAL_VIEWS), (tile + LABEL_HEIGHT) * len(labels)))
        draw = ImageDraw.Draw(sheet)
        for column, (view, axes) in enumerate(VISUAL_VIEWS.items()):
            camera = camera_for(
                bounds,
                axes,
                PREVIEW_SIZE,
                perspective=view == "perspective",
                clip=bool(region),
                scene_bounds_mm=bounds_mm,
            )
            original = rasterize(source_triangles, camera)
            lego = rasterize(surface.triangles, camera)
            source_lighting = frame_lighting(source_triangles, original, camera)
            lego_lighting = frame_lighting(surface.triangles, lego, camera)
            images = [
                shade(original, source_lighting, SOURCE_GRAY),
                shade(lego, lego_lighting, LEGO_GRAY),
            ]
            if use_color:
                images.extend(
                    (
                        shade(original, source_lighting, SOURCE_GRAY, source.appearance),
                        shade(lego, lego_lighting, colored_faces),
                    )
                )
            for row, ((name, label), image) in enumerate(zip(labels, images, strict=True)):
                x, y = column * tile, row * (tile + LABEL_HEIGHT)
                draw.rectangle((x, y, x + tile, y + LABEL_HEIGHT), fill="white")
                draw.text((x + 8, y + 7), f"{label} / {view}", fill="#26313d")
                sheet.paste(
                    image.resize((tile, tile), Image.Resampling.LANCZOS), (x, y + LABEL_HEIGHT)
                )
                image.save(output / f"{region}{name}-{view}.png")
        sheet.save(output / f"{region}shaded-comparison.png")


def _save_visual_glb(
    output: Path,
    surface: AssemblySurface,
    placements: tuple[core.BrickPlacement, ...],
    status: str,
) -> None:
    vertices = surface.triangles.reshape(-1, 3)[:, (0, 2, 1)] * (0.001, 0.001, -0.001)
    colors = np.asarray([REFINEMENT_COLORS_BY_KEY[part.color].rgb for part in placements])
    colors = np.rint(srgb_to_linear(colors / 255) * 255).astype(np.uint8)
    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=np.arange(len(vertices)).reshape(-1, 3),
        vertex_colors=np.repeat(colors[surface.part_indices], 3, axis=0),
        process=False,
    )
    name = f"{status}-visual-LDraw-and-nominal-proxies"
    scene = trimesh.Scene()
    scene.add_geometry(mesh, geom_name=name, node_name=name)
    glb = scene.export(file_type="glb")  # type: ignore[no-untyped-call]
    (output / f"{name}.glb").write_bytes(glb)


def canonical_glb_export(artifact: dict[str, object]) -> bytes:
    """Export reviewed canonical placements as authored, instanced glTF meshes."""
    # Apply the same representation, identity, source-frame and pose contract as LDraw.
    canonical_ldraw_export(artifact)
    placements = cast(list[dict[str, Any]], artifact["placements"])
    scene = trimesh.Scene()
    geometries: set[str] = set()
    world_basis = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), dtype=float)
    rotations = {
        0: ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        90: ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
        180: ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
        270: ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
    }
    for index, row in enumerate(placements):
        part_id = row["partId"]
        part = PART_BY_ID[part_id]
        frame = ldraw_source_frame(part_id)
        color = REFINEMENT_COLORS_BY_KEY[row["color"]]
        geometry_name = f"{part_id}__{color.ldraw_code}"
        if geometry_name not in geometries:
            asset = load_part_geometry(part_id)
            if asset is None:
                raise ValueError(f"Missing authored geometry for {part_id}.")
            vertices = (np.asarray(asset.positions).reshape(-1, 3) + visual_offset(part_id)) * (
                0.008,
                0.008,
                0.0032,
            )
            faces = np.asarray(asset.indices).reshape(-1, 3).copy()
            if not frame.preserves_handedness:
                # A reflecting source-to-canonical mapping reverses triangle orientation.
                faces = faces[:, (0, 2, 1)]
            rgba = np.append(np.rint(srgb_to_linear(np.asarray(color.rgb) / 255) * 255), 255)
            material = trimesh.visual.material.PBRMaterial(  # type: ignore[no-untyped-call]
                name=f"ldraw:{color.ldraw_code}",
                baseColorFactor=rgba.astype(np.uint8),
                metallicFactor=0.0,
                roughnessFactor=0.8,
                doubleSided=True,
            )
            mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
            mesh.visual = trimesh.visual.TextureVisuals(material=material)  # type: ignore[no-untyped-call]
            scene.geometry[geometry_name] = mesh
            geometries.add(geometry_name)
        angle = row["orientationDegrees"]
        length, width = part.length_studs * 0.008, part.width_studs * 0.008
        shift = {0: (0, 0), 90: (0, length), 180: (length, width), 270: (width, 0)}[angle]
        position = row["position"]
        canonical_translation = np.array(
            (
                position["x"] * 0.008 + shift[0],
                position["y"] * 0.008 + shift[1],
                position["z"] * 0.0032,
            )
        )
        transform = np.eye(4)
        transform[:3, :3] = world_basis @ np.asarray(rotations[angle])
        transform[:3, 3] = world_basis @ canonical_translation
        scene.graph.update(  # type: ignore[no-untyped-call]
            frame_to=f"placement_{index:06d}", matrix=transform, geometry=geometry_name
        )
    result = scene.export(file_type="glb")  # type: ignore[no-untyped-call]
    if not isinstance(result, bytes):
        raise ValueError("GLB export did not produce bytes.")
    return result
