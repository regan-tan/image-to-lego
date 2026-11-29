"""Matched CAD renders, material diagnostics, and owner views for V8.18."""

import argparse
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry
from app.conversion.v8_outputs import _cloud_distance
from app.conversion.v8_visuals import (
    DEPTH_SIZE,
    VISUAL_VIEWS,
    camera_for,
    frame_lighting,
    rasterize,
    shade,
)
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_surface import View, depth_measurement, face_normals
from app.conversion.v84_reconstruction import _ray_points
from app.conversion.v84_run import DISTANCE_SAMPLE_PITCH_PIXELS
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from app.conversion.v88_pose import LOCAL_TO_LDRAW, MM_PER_LDU
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v812 import check_memory
from scripts.run_geometry_first_v816 import recorded_stock
from scripts.v815_visuals import depth_image
from scripts.v817_evidence import COLOURS, decode_type_one
from scripts.v818_benchmark import grid_bounds, load_case

LABEL_HEIGHT = 24
VIEWS = ("front", "side")
MATERIAL_PIXELS = 360


def assembly_mesh(
    studio: Path, folder: Path, scale: float, crop: np.ndarray | None
) -> tuple[np.ndarray, np.ndarray]:
    record = _json(folder / "canonical-physical-poses.json")
    count = record.get("foundationParts")
    if count is None:
        count = _json(folder / "result.json")["foundationParts"]
    lines = [
        row
        for row in (folder / "model.ldr").read_text(encoding="utf-8").splitlines()
        if row.startswith("1 ")
    ]
    if len(lines) != record["partCount"] or not 0 < count < len(lines):
        raise ValueError("Authored render source has inconsistent subject and foundation rows.")
    to_application = np.asarray(LOCAL_TO_LDRAW)
    mesh = []
    palette: list[tuple[int, int, int]] = []
    for line in lines[:-count]:
        colour, ldraw = decode_type_one(studio, line)
        triangles = (
            (ldraw @ to_application) * MM_PER_LDU - (0, 0, FOUNDATION_HEIGHT * CELL_MM[2])
        ) * scale
        if crop is not None:
            keep = ((triangles.max(axis=1) >= crop[0]) & (triangles.min(axis=1) <= crop[1])).all(
                axis=1
            )
            triangles = triangles[keep]
        if len(triangles):
            mesh.append(triangles)
            palette.extend([COLOURS[colour].rgb] * len(triangles))
    normals_ready = np.concatenate(mesh) if mesh else np.empty((0, 3, 3))
    return normals_ready, np.asarray(palette, dtype=np.uint8).reshape(-1, 3)


def compare(
    studio: Path,
    folder: Path,
    source: SourceGeometry,
    bounds: np.ndarray,
    models: list[tuple[str, Path, float]],
    name: str,
    *,
    crop: bool = False,
) -> None:
    size = DEPTH_SIZE
    row = size + LABEL_HEIGHT
    rendered = Image.new("RGB", (size * len(VIEWS), row * (1 + len(models))), "white")
    errors = Image.new("RGB", (size * len(VIEWS), row * len(models)), "white")
    labels, error_labels = ImageDraw.Draw(rendered), ImageDraw.Draw(errors)
    cameras = [camera_for(bounds, VISUAL_VIEWS[view], size, clip=crop) for view in VIEWS]
    source_triangles = source.vertices_mm[source.faces]
    source_normals = face_normals(source_triangles)
    reference = []
    metrics: dict[str, Any] = {}
    for j, camera in enumerate(cameras):
        frame = rasterize(source_triangles, camera)
        reference.append(frame)
        image = shade(
            frame,
            frame_lighting(source_triangles, frame, camera),
            np.asarray((170, 175, 178)),
            source.appearance,
        )
        rendered.paste(image, (j * size, LABEL_HEIGHT))
        labels.text((j * size + 8, 5), f"Original continuous source / {VIEWS[j]}", fill="black")
    for i, (label, model, scale) in enumerate(models, start=1):
        triangles, colours = assembly_mesh(studio, model, scale, bounds if crop else None)
        normals = face_normals(triangles)
        before_points: list[np.ndarray] = []
        after_points: list[np.ndarray] = []
        measurements = {}
        for j, camera in enumerate(cameras):
            x, y = j * size, i * row
            frame = rasterize(triangles, camera)
            view = View(camera, reference[j], frame)
            depth = depth_measurement(view, source_normals, normals)
            span = depth["combinedRayCount"]
            depth["silhouetteIoU"] = depth["comparedPixels"] / span if span else None
            measurements[VIEWS[j]] = depth
            stride = DISTANCE_SAMPLE_PITCH_PIXELS
            for picture, points in ((view.source, before_points), (view.assembly, after_points)):
                ys, xs = np.nonzero(picture.visible[::stride, ::stride])
                points.append(_ray_points(picture.depth, ys * stride, xs * stride, view))
            image = shade(frame, frame_lighting(triangles, frame, camera), colours)
            rendered.paste(image, (x, y + LABEL_HEIGHT))
            labels.text((x + 8, y + 5), f"{label} / {VIEWS[j]}", fill="black")
            errors.paste(depth_image(reference[j], frame), (x, y - row + LABEL_HEIGHT))
            error_labels.text((x + 8, y - row + 5), f"{label} / {VIEWS[j]}", fill="black")
        first, last = np.concatenate(before_points), np.concatenate(after_points)
        distance = (
            _cloud_distance(first, last, float(np.linalg.norm(bounds[1] - bounds[0])))
            if len(first) and len(last)
            else None
        )
        if distance is not None:
            distance.pop("samplesPerSurface")
        metrics[label] = {
            "authoredViews": measurements,
            "modelToComparisonFrameScale": scale,
            "visibleSurfaceDistance": distance,
        }
        del triangles, colours, normals
        check_memory()
    rendered.save(folder / f"{name}.png")
    errors.save(folder / f"{name}-depth-errors.png")
    _write(
        folder / f"{name}-authored-metrics.json",
        {
            "scope": "Supplemental authored comparison, in the rendered frame.",
            "units": "mm in the comparison frame",
            "views": VIEWS,
            "sourceWidthInFrameMm": float(np.ptp(source.vertices_mm[:, 0])),
            "boundsMm": bounds.tolist(),
            "assemblies": metrics,
        },
    )


def material_map(path: Path, masks: Path) -> None:
    with np.load(masks, allow_pickle=False) as data:
        occupied = data["subject"]
        shell = data["adaptiveShell"] & ~occupied
        reinforcement = data["adaptiveReinforcement"] & ~occupied
        outside = occupied & ~data["permission"]
    image = Image.new("RGB", (2 * MATERIAL_PIXELS, MATERIAL_PIXELS + 42), "white")
    draw = ImageDraw.Draw(image)
    for j, (axis, name) in enumerate(((1, "Front"), (0, "Side"))):
        projection = occupied.any(axis=axis).T[::-1]
        pixels = np.full((*projection.shape, 3), 245, dtype=np.uint8)
        pixels[projection] = (200, 203, 205)
        pixels[shell.any(axis=axis).T[::-1]] = (164, 45, 119)
        pixels[reinforcement.any(axis=axis).T[::-1]] = (28, 132, 153)
        pixels[outside.any(axis=axis).T[::-1]] = (230, 141, 35)
        panel = Image.fromarray(pixels)
        panel.thumbnail((MATERIAL_PIXELS, MATERIAL_PIXELS), Image.Resampling.NEAREST)
        if max(panel.size) < MATERIAL_PIXELS:
            ratio = MATERIAL_PIXELS / max(panel.size)
            panel = panel.resize(
                (round(panel.width * ratio), round(panel.height * ratio)), Image.Resampling.NEAREST
            )
        image.paste(panel, (j * MATERIAL_PIXELS + (MATERIAL_PIXELS - panel.width) // 2, 20))
        draw.text((j * MATERIAL_PIXELS + 8, 5), f"{name} material projection", fill="black")
    draw.text(
        (8, MATERIAL_PIXELS + 25),
        "Pink missing shell  /  Teal missing reinforcement  /  Orange inherited outside permission",
        fill="black",
    )
    image.save(path)


def draw_dependencies(path: Path, record: dict[str, Any]) -> None:
    region = record["dependencyRegion"]
    origin = [(a, b) for a, b in region["bounds"]]
    image = Image.new("RGB", (800, 440), "white")
    draw = ImageDraw.Draw(image)
    for screen, (axes, title) in enumerate((((0, 2), "Front X/Z"), ((1, 2), "Side Y/Z"))):
        a, b = axes
        left = screen * 400 + 25
        floor = 380
        step = 310 / max(origin[a][1] - origin[a][0], origin[b][1] - origin[b][0])

        poses = [(owner["pose"], "#7d8892", 2) for owner in region["owners"].values()]
        poses.extend((part, "#007c87", 3) for part in region["routes"][0]["poses"])
        for row, outline, width in poses:
            body = envelope(recorded_stock(row))
            draw.rectangle(
                (
                    left + (body[a].start - origin[a][0]) * step,
                    floor - (body[b].stop - origin[b][0]) * step,
                    left + (body[a].stop - origin[a][0]) * step,
                    floor - (body[b].start - origin[b][0]) * step,
                ),
                outline=outline,
                width=width,
            )

        x, y, z = record["seed"]
        seed = (x, y, z)
        sx = left + (seed[a] + 0.5 - origin[a][0]) * step
        sy = floor - (seed[b] + 0.5 - origin[b][0]) * step
        draw.ellipse((sx - 4, sy - 4, sx + 4, sy + 4), fill="#b52174")
        draw.text((left, 10), title, fill="black")
    draw.text(
        (22, 405),
        "Gray retained owners in the transaction  /  Teal first witness  /  Pink target",
        fill="black",
    )
    image.save(path)


def render_study(args: argparse.Namespace) -> None:
    frozen = _json(args.output / "frozen-protocol.json")
    outcomes = {
        name: _json(args.output / name / "results.json")
        for name in ("bust", "duck", "mansion", "cylinder")
    }
    _write(
        args.output / "multi-source-baseline-comparison.json",
        {
            name: {
                "sha256": frozen["sources"][name]["sha256"],
                "widthStuds": frozen["sources"][name]["widthStuds"],
                "partCap": frozen["sources"][name]["combinedCap"],
                "grid": frozen["cases"][name]["grid"],
                **result["baseline"],
                "adaptiveOmissions": result["adaptiveOmissions"],
                "optimisticRectangleOmissionsReachable": result[
                    "optimisticRectangleOmissionsReachable"
                ],
            }
            for name, result in outcomes.items()
        },
    )
    directory = args.output / "visuals"
    directory.mkdir()
    demand, _, _, bust_folder, _ = load_case(args, "bust")
    candidates = [
        ("Arm B locked 64", args.previous / "arm-b", 1.0),
        ("Fresh 64", args.output / "resolution-64/assembly", 1.0),
        (
            "Fresh 72 in width-normalized coordinates",
            args.output / "resolution-72/assembly",
            64 / 72,
        ),
    ]
    compare(
        args.studio,
        directory,
        demand.source,
        grid_bounds(demand.permission),
        candidates,
        "bust-matched-resolution",
    )
    material_map(directory / "bust-missing-excess-material.png", bust_folder / "frozen-masks.npz")
    result = _json(bust_folder / "results.json")["regionalSnapshot"]
    if result:
        seed = np.asarray(result["seed"])
        padding = np.array((4, 4, 6))
        bounds = (
            np.asarray(
                (
                    np.maximum(seed - padding, 0),
                    np.minimum(seed + padding + 1, demand.permission.shape),
                )
            )
            * CELL_MM
        )
        compare(
            args.studio,
            directory,
            demand.source,
            bounds,
            [
                candidates[0],
                (f"Retained + {result['arm']} region", bust_folder / "best-regional-snapshot", 1.0),
            ],
            "bust-regional-before-and-after",
            crop=True,
        )
    regions = [
        r
        for r in _json(bust_folder / "regional-ledger.json")
        if r.get("dependencyRegion", {}).get("owners")
    ]
    if regions:
        example = max(
            regions,
            key=lambda r: (r["acceptedAuthoredGainMmRays"], len(r["dependencyRegion"]["owners"])),
        )
        draw_dependencies(directory / "bust-dependency-neighborhood.png", example)
        _write(
            directory / "dependency-figure.json",
            {k: example[k] for k in ("seed", "cohort", "arm", "status", "dependencyRegion")},
        )
    for case in ("duck", "mansion", "cylinder"):
        geometry, _, _, folder, _ = load_case(args, case)
        result = _json(folder / "results.json")["regionalSnapshot"]
        models = [("Locked upright", folder / "arm-a-locked", 1.0)]
        if result:
            models.append(
                (f"{result['arm']} regional snapshot", folder / "best-regional-snapshot", 1.0)
            )
        compare(
            args.studio, directory, geometry.source, grid_bounds(geometry.permission), models, case
        )
        if result:
            seed = np.asarray(result["seed"])
            padding = np.array((4, 4, 6))
            low = np.maximum(seed - padding, 0)
            high = np.minimum(seed + padding + 1, geometry.permission.shape)
            compare(
                args.studio,
                directory,
                geometry.source,
                np.asarray((low, high)) * CELL_MM,
                models,
                f"{case}-regional-before-and-after",
                crop=True,
            )
        material_map(directory / f"{case}-missing-excess-material.png", folder / "frozen-masks.npz")
