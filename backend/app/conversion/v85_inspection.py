"""Placement-derived component diagnostics and inspection sheets for V8.5."""

from collections import Counter
from colorsys import hsv_to_rgb
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.core import BrickPlacement
from app.conversion.geometry_first_v8 import CELL_MM, CellClass, SourceGeometry, SourceVolume
from app.conversion.v8_inspection import AssemblySurface
from app.conversion.v8_visuals import (
    VISUAL_VIEWS,
    ViewAxes,
    camera_for,
    frame_lighting,
    rasterize,
    shade,
)
from app.conversion.v83_mechanics import AssemblyIndex, body_cells, components, envelope
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v84_parts import _world_interfaces

PREVIEW_PIXELS = 420
GROUND_MAP_CELL_PIXELS = 12
UNDERSIDE: ViewAxes = ((1, 0, 0), (0, -1, 0), (0, 0, -1))


def bounds_mm(placements: tuple[BrickPlacement, ...]) -> np.ndarray:
    sections = [envelope(p) for p in placements]
    return (
        np.asarray(
            [
                (min(s.start for s in axis), max(s.stop for s in axis))
                for axis in zip(*sections, strict=True)
            ]
        ).T
        * CELL_MM
    )


def component_diagnostics(
    index: AssemblyIndex, source: SourceGeometry, volume: SourceVolume
) -> tuple[list[dict[str, object]], np.ndarray, dict[int, list[tuple[float, float, float]]]]:
    triangles = source.vertices_mm[source.faces]
    sheet = triangles[(triangles[..., 2] <= CELL_MM[2]).all(axis=1)]
    sheet_cells = np.zeros(volume.target.shape[:2], dtype=bool)
    if len(sheet):
        extent = np.asarray(volume.target.shape) * CELL_MM
        camera = camera_for(np.array(((0, 0, 0), extent)), VISUAL_VIEWS["top"], PREVIEW_PIXELS)
        ys, xs = np.nonzero(rasterize(sheet, camera).visible)
        center = (camera.size - 1) / 2
        x = np.floor(((xs - center) / camera.pixels_per_mm + camera.center[0]) / CELL_MM[0])
        y = np.floor(((center - ys) / camera.pixels_per_mm + camera.center[1]) / CELL_MM[1])
        valid = (x >= 0) & (x < sheet_cells.shape[0]) & (y >= 0) & (y < sheet_cells.shape[1])
        sheet_cells[x[valid].astype(int), y[valid].astype(int)] = True

    parents: dict[int, int | None] = {}
    for idx in sorted(index.placements, key=lambda i: (index.placements[i].position.z, i)):
        z = index.placements[idx].position.z
        lower = sorted(j for j in index.links[idx] if index.placements[j].position.z < z)
        if z > 0 and (not lower or lower[0] not in parents):
            raise ValueError("Baseline placement lacks a descending connector path to ground.")
        parents[idx] = lower[0] if z else None

    reports = []
    colours = np.empty((len(index.placements), 3), dtype=np.uint8)
    all_receivers = {}
    for number, group in enumerate(components(index.links)):
        members = sorted(group)
        placements = tuple(index.placements[i] for i in members)
        bounds = bounds_mm(placements)
        rgb = tuple(round(c * 255) for c in hsv_to_rgb((number * 0.61803398875) % 1, 0.72, 0.86))
        colours[members] = rgb
        ground = []
        source_classes: Counter[str] = Counter()
        observed = 0
        for idx, p in zip(members, placements, strict=True):
            section = envelope(p)
            occupied = body_cells(p, positive_volume=False)
            source_classes.update(
                CellClass(c).name.lower() for c in volume.classes[section][occupied]
            )
            observed += int(np.count_nonzero(volume.observed_surface[section] & occupied))
            if p.position.z:
                continue
            receivers = [c.coordinate for c in _world_interfaces(p)[1]]
            all_receivers[idx] = receivers
            plane = [(x, y) for x, y, z in receivers if z == 0]
            ground.append(
                {
                    "placementIndex": idx,
                    "partId": p.brick_type.part_id,
                    "bottomReceiversStudsPlates": receivers,
                    "planeReceiverCount": len(plane),
                    "groundCellsOverSourceSlabProjection": int(
                        np.count_nonzero(sheet_cells[section[:2]] & occupied[:, :, 0])
                    ),
                    "planeReceiversInSourceSlabProjectionCells": sum(
                        bool(sheet_cells[int(x), int(y)]) for x, y in plane
                    ),
                }
            )
        reports.append(
            {
                "componentId": f"component-{members[0]:04d}",
                "colorRgb": rgb,
                "placementCount": len(members),
                "boundsMm": bounds.tolist(),
                "plateHeightRange": (bounds[:, 2] / CELL_MM[2]).round().astype(int).tolist(),
                "partCounts": dict(
                    sorted(Counter(p.brick_type.part_id for p in placements).items())
                ),
                "groundContacts": ground,
                "groundPathParentByPlacement": {idx: parents[idx] for idx in members},
                "sourceCellClassCounts": dict(source_classes),
                "observedSourceCells": observed,
            }
        )
    return reports, colours, all_receivers


def save_contact_map(
    output: Path,
    index: AssemblyIndex,
    colours: np.ndarray,
    receivers: dict[int, list[tuple[float, float, float]]],
    contacts: dict[int, tuple[int, int]],
) -> None:
    width, depth = index.allowed.shape[:2]
    scale = GROUND_MAP_CELL_PIXELS
    image = Image.new("RGB", (width * scale, depth * scale + 28), "white")
    draw = ImageDraw.Draw(image)
    for x, y in np.argwhere(index.owners[:, :, 0] >= 0):
        idx = index.owners[x, y, 0]
        py = (depth - 1 - y) * scale
        draw.rectangle(
            (x * scale, py, (x + 1) * scale - 1, py + scale - 1), fill=tuple(colours[idx])
        )
    for idx, points in receivers.items():
        for x, y, z in points:
            if z != 0:
                continue
            px, py = x * scale, (depth - y) * scale
            selected = contacts.get(idx) == (int(x), int(y))
            radius = 4 if selected else 2
            draw.ellipse(
                (px - radius, py - radius, px + radius, py + radius),
                fill="black" if selected else "white",
            )
    draw.text(
        (6, depth * scale + 7),
        "White: plane receiver   Black: selected receiver   Fill: original component",
        fill="black",
    )
    image.save(output / "ground-contact-map.png")


def save_inspection_sheet(
    output: Path,
    rows: list[tuple[str, AssemblySurface, np.ndarray]],
    bounds: np.ndarray,
    views: dict[str, ViewAxes],
    *,
    clip: bool = False,
) -> None:
    size = PREVIEW_PIXELS
    label_height = 25
    sheet = Image.new("RGB", (len(views) * size, len(rows) * (size + label_height)), "white")
    draw = ImageDraw.Draw(sheet)
    for column, (view, axes) in enumerate(views.items()):
        camera = camera_for(bounds, axes, size, perspective=view == "perspective", clip=clip)
        for row, (label, surface, colours) in enumerate(rows):
            frame = rasterize(surface.triangles, camera)
            image = shade(
                frame,
                frame_lighting(surface.triangles, frame, camera),
                colours[surface.part_indices],
            )
            left, top = column * size, row * (size + label_height)
            draw.text((left + 8, top + 6), f"{label} / {view}", fill="black")
            sheet.paste(image, (left, top + label_height))
    sheet.save(output)


def placement_colours(placements: tuple[BrickPlacement, ...]) -> np.ndarray:
    return np.asarray([REFINEMENT_COLORS_BY_KEY[p.color].rgb for p in placements])
