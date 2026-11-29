"""Matched V8.7 inspection images drawn from source and exported poses."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry
from app.conversion.v8_inspection import SOURCE_GRAY, AssemblySurface
from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, frame_lighting, rasterize, shade
from app.conversion.v83_surface import View
from app.conversion.v85_inspection import save_inspection_sheet
from app.conversion.v86_inspection import VIEWS

INSPECTION_SIZE = 420
LABEL_HEIGHT = 25
ERROR_RANGE_MM = 16.0
BEFORE_MISSING = (40, 100, 220)
AFTER_MISSING = (217, 42, 90)


def comparison(
    output: Path,
    source: SourceGeometry,
    panels: list[tuple[str, AssemblySurface, np.ndarray]],
    bounds: np.ndarray,
    *,
    monochrome: bool = False,
    clip: bool = False,
    crown: bool = False,
) -> None:
    views = {"top": VISUAL_VIEWS["top"], "perspective": VIEWS["perspective"]} if crown else VIEWS
    size = INSPECTION_SIZE
    image = Image.new(
        "RGB", (size * len(views), (size + LABEL_HEIGHT) * (len(panels) + 1)), "white"
    )
    labels = ImageDraw.Draw(image)
    source_mesh = source.vertices_mm[source.faces]
    color = np.asarray(COLORS_BY_KEY[DEFAULT_COLOR].rgb)
    for col, (view, axes) in enumerate(views.items()):
        camera = camera_for(bounds, axes, size, perspective=view == "perspective", clip=clip)
        frame = rasterize(source_mesh, camera)
        original = shade(
            frame,
            frame_lighting(source_mesh, frame, camera),
            color if monochrome else SOURCE_GRAY,
            None if monochrome else source.appearance,
        )
        image.paste(original, (col * size, LABEL_HEIGHT))
        labels.text((col * size + 8, 5), f"Original source / {view}", fill="black")
        for row, (label, surface, colours) in enumerate(panels, 1):
            frame = rasterize(surface.triangles, camera)
            pixels = shade(
                frame,
                frame_lighting(surface.triangles, frame, camera),
                color if monochrome else colours[surface.part_indices],
            )
            y = row * (size + LABEL_HEIGHT)
            image.paste(pixels, (col * size, y + LABEL_HEIGHT))
            labels.text((col * size + 8, y + 5), f"{label} / {view}", fill="black")
    image.save(output)


def error_sheet(output: Path, before: dict[str, View], after: dict[str, View]) -> None:
    size = next(iter(before.values())).camera.size
    sheet = Image.new("RGB", (len(before) * size, 2 * (size + LABEL_HEIGHT)), "white")
    labels = ImageDraw.Draw(sheet)
    for row, (stage, frames) in enumerate((("V8.6", before), ("V8.7 result", after))):
        for col, (name, view) in enumerate(frames.items()):
            src, body = view.source, view.assembly
            matched = src.visible & body.visible
            pixels = np.full((*src.depth.shape, 3), 245, dtype=np.uint8)
            error = np.clip((body.depth[matched] - src.depth[matched]) / ERROR_RANGE_MM, -1, 1)
            pixels[matched] = 232 - np.round(
                np.abs(error)[:, None] * np.where(error[:, None] > 0, (0, 192, 192), (192, 125, 0))
            ).astype(np.uint8)
            pixels[src.visible & ~body.visible] = (99, 25, 141)
            pixels[body.visible & ~src.visible] = (217, 108, 0)
            y = row * (size + LABEL_HEIGHT)
            sheet.paste(Image.fromarray(pixels), (col * size, y + LABEL_HEIGHT))
            labels.text((col * size + 4, y + 6), f"{stage} / {name}", fill="black")
    sheet.save(output)


def boundary_map(
    output: Path, cells: np.ndarray, colours: np.ndarray, shape: tuple[int, ...], legend: str
) -> None:
    """Project cell evidence along three axes, preferring the last legend class."""
    scale = 3
    canvas = Image.new("RGB", (max(shape) * scale * 3, max(shape) * scale + 48), "white")
    draw = ImageDraw.Draw(canvas)
    for col, (a, b, label) in enumerate(((0, 2, "X/Z"), (1, 2, "Y/Z"), (0, 1, "X/Y"))):
        top = 48
        pixels = np.full((shape[b], shape[a], 3), 246, dtype=np.uint8)
        for row, colour in zip(cells, colours, strict=True):
            pixels[shape[b] - 1 - row[b], row[a]] = colour
        image = Image.fromarray(pixels).resize(
            (shape[a] * scale, shape[b] * scale), Image.Resampling.NEAREST
        )
        canvas.paste(image, (col * max(shape) * scale, top))
        draw.text((col * max(shape) * scale + 4, 30), label, fill="black")
    draw.text((4, 5), legend, fill="black")
    canvas.save(output)


def missing_map(output: Path, before: np.ndarray, after: np.ndarray) -> None:
    recovered, remaining = np.argwhere(before & ~after), np.argwhere(after)
    boundary_map(
        output,
        np.concatenate((recovered, remaining)),
        np.asarray([BEFORE_MISSING] * len(recovered) + [AFTER_MISSING] * len(remaining)),
        before.shape,
        "Historical observed cells inside target | blue: recovered | pink: missing",
    )


def patch_sheet(
    output: Path,
    panels: list[tuple[str, AssemblySurface, np.ndarray]],
    seeds: list[list[int]],
    roi: np.ndarray,
) -> None:
    if seeds:
        cell = np.asarray(seeds[0])
        bounds = np.array((cell - (3, 3, 8), cell + (4, 4, 7))) * CELL_MM
    else:
        bounds = roi
    save_inspection_sheet(output, panels, bounds, VIEWS, clip=True)
