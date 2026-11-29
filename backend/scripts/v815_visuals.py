"""Matched authored renders and frozen-camera depth error for the 64-stud benchmark."""

import argparse
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.core import BrickPlacement
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, frame_lighting, rasterize, shade
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import capture
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from app.conversion.v85_inspection import placement_colours
from app.conversion.v87_run import _saved_placements
from app.conversion.v813_coverage import stock_shapes
from scripts.run_geometry_first_v88 import _json
from scripts.run_geometry_first_v812 import check_memory
from scripts.run_geometry_first_v815 import demand_for
from scripts.v89_principal import _authentic_visual

PIXELS = 400
LABEL_HEIGHT = 24
ERROR_DISPLAY_LIMIT_MM = 16.0


def depth_image(original: Any, candidate: Any) -> Image.Image:
    colors = np.full((*original.depth.shape, 3), 240, dtype=np.uint8)
    shared = original.visible & candidate.visible
    error = np.minimum(
        np.abs(original.depth[shared] - candidate.depth[shared]) / ERROR_DISPLAY_LIMIT_MM, 1
    )
    colors[shared] = np.column_stack((60 + 195 * error, 85 + 120 * (1 - error), 230 - 170 * error))
    colors[original.visible & ~candidate.visible] = (158, 28, 125)
    colors[candidate.visible & ~original.visible] = (242, 143, 21)
    return Image.fromarray(colors)


def patch_box(seed: list[int]) -> np.ndarray:
    point = np.asarray(seed)
    return np.asarray((point - (5, 5, 7), point + (6, 6, 8))) * CELL_MM


def render(
    args: argparse.Namespace,
    comparison: dict[str, Any],
    *,
    assembly_rows: list[tuple[str, Path | None]] | None = None,
    crop_seed: list[int] | None = None,
) -> None:
    demand = demand_for(args)
    mesh = demand.source.vertices_mm[demand.source.faces]
    ids = np.arange(len(mesh))
    source_color = (
        demand.source.appearance.sample(ids, np.full((len(mesh), 3), 1 / 3))
        if demand.source.appearance
        else None
    )
    if source_color is None:
        source_color = np.full((len(mesh), 3), 170)
    full = np.asarray((mesh.min(axis=(0, 1)), mesh.max(axis=(0, 1))))
    full[0, 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
    paths: list[tuple[str, Path | None]] = [
        ("Continuous source", None),
        ("V8.9 reference / incomplete coverage", args.baseline),
        ("V8.12-A / incomplete diagnostic", args.adaptive),
    ]
    if comparison["bestExisting"]:
        paths.append(
            (
                "V8.15 existing reconstruction / incomplete diagnostic",
                args.output / comparison["bestExisting"],
            )
        )
    if comparison["bestFresh"]:
        paths.append(
            (
                "V8.15 fresh construction / incomplete diagnostic",
                args.output / comparison["bestFresh"],
            )
        )
    if assembly_rows is not None:
        paths = assembly_rows
    specs = {
        "matched-full": (full, ("front", "side", "perspective"), False),
        "matched-head": (demand.roi, ("front", "side", "perspective"), True),
        "head-monochromatic": (demand.roi, ("front", "side", "perspective"), True),
        "full-monochromatic": (full, ("front", "side"), False),
        "interior-cutaway": (full, ("front", "perspective"), False),
    }
    if crop_seed is not None:
        specs["recovered-exterior"] = (patch_box(crop_seed), ("front", "side", "rear"), True)
    regional_seed = None
    regional_path = args.output / "arm-b/regional-replacement.json"
    if regional_path.is_file():
        accepted = [row for row in _json(regional_path) if row["status"] == "accepted"]
        if accepted:
            best = max(
                accepted,
                key=lambda row: (row["projectedAdaptiveRecovered"], row["adaptiveRecovered"]),
            )
            regional_seed = best["seed"]
            specs["regional-replacement"] = (
                patch_box(regional_seed),
                ("front", "side", "perspective"),
                True,
            )
            if best["projectedAdaptiveRecovered"]:
                specs["recovered-exterior"] = (
                    patch_box(regional_seed),
                    ("front", "side", "rear"),
                    True,
                )
    support_path = args.output / "arm-c/before/initial-packing.json"
    if support_path.is_file():
        accepted = [row for row in _json(support_path)["routes"] if row["constructed"]]
        if accepted:
            best = max(accepted, key=lambda row: (len(row["consumers"]), -row["routeCost"]))
            specs["planned-support-region"] = (
                patch_box(best["seed"]),
                ("front", "side", "perspective"),
                True,
            )
            draw_support_comparison(args, patch_box(best["seed"]))

    row_height = PIXELS + LABEL_HEIGHT
    panels = {
        name: Image.new("RGB", (len(views) * PIXELS, row_height * len(paths)), "white")
        for name, (_, views, _) in specs.items()
    }
    errors = {
        name: Image.new("RGB", (3 * PIXELS, row_height * (len(paths) - 1) + LABEL_HEIGHT), "white")
        for name in ("head", "full")
    }
    archived_parts: dict[Path, tuple[BrickPlacement, ...]] = {}
    for row, (caption, path) in enumerate(paths):
        if path is None:
            triangles, owners, palette = mesh, ids, source_color
        else:
            saved = _json(path / "canonical-lego-model.json")
            parts = _saved_placements(saved)
            archived_parts[path] = parts
            surface, _ = _authentic_visual(
                parts, args.ldraw, None, colour_ids=[p["colorId"] for p in saved["placements"]]
            )
            triangles, owners, palette = (
                surface.triangles,
                surface.part_indices,
                placement_colours(parts),
            )
            triangles[..., 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
        for name, (bounds, views, clip) in specs.items():
            subset, owner = triangles, owners
            if clip or name == "interior-cutaway":
                if name == "interior-cutaway":
                    keep = (triangles[..., 1] <= full[:, 1].mean()).all(axis=1)
                else:
                    keep = (triangles.max(axis=1) >= bounds[0]).all(axis=1)
                    keep &= (triangles.min(axis=1) <= bounds[1]).all(axis=1)
                subset, owner = triangles[keep], owners[keep]
            panel = panels[name]
            ink = ImageDraw.Draw(panel)
            rgb = palette[owner]
            if name.endswith("monochromatic"):
                rgb = np.full(rgb.shape, 164, dtype=np.uint8)
            for column, view in enumerate(views):
                camera = camera_for(
                    bounds, VISUAL_VIEWS[view], PIXELS, perspective=view == "perspective", clip=clip
                )
                frame = rasterize(subset, camera)
                image = shade(frame, frame_lighting(subset, frame, camera), rgb)
                x, y = column * PIXELS, row * row_height
                ink.text((x + 6, y + 5), f"{caption} / {view}", fill="black")
                panel.paste(image, (x, y + LABEL_HEIGHT))
        del triangles
        check_memory()
        if path is None:
            continue
        count = {
            args.baseline: 599,
            args.adaptive: _json(args.adaptive / "part-allocation.json")["foundation"],
        }.get(path)
        if count is None:
            count = _json(path / "result.json")["foundationParts"]
        subject = tuple(lift(p, -FOUNDATION_HEIGHT) for p in parts[:-count])
        grid_box = np.asarray(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
        for scope, bounds in (("full", grid_box), ("head", demand.roi)):
            evidence = capture(demand.source, subject, bounds, clip=scope == "head")
            panel = errors[scope]
            ink = ImageDraw.Draw(panel)
            for column, view in enumerate(("front", "side", "rear")):
                data = evidence.views[view]
                x, y = column * PIXELS, (row - 1) * row_height
                ink.text((x + 6, y + 5), f"{caption} / {view}", fill="black")
                panel.paste(depth_image(data.source, data.assembly), (x, y + LABEL_HEIGHT))
            del evidence
            check_memory()

    for name, panel in panels.items():
        panel.save(args.output / f"{name}.png")
    for scope, panel in errors.items():
        ImageDraw.Draw(panel).text(
            (6, panel.height - LABEL_HEIGHT + 5),
            "Blue to red: 0 to 16+ mm shared-ray depth error. Purple: missing. Orange: excess.",
            fill="black",
        )
        panel.save(args.output / f"continuous-{scope}-error.png")

    if assembly_rows is None:
        draw_transactions(args, archived_parts[args.baseline])


def draw_transactions(args: argparse.Namespace, original: tuple[BrickPlacement, ...]) -> None:
    trial_path = args.output / "regional-comparison.json"
    if not trial_path.is_file():
        return
    stock = {(s.part.part_id, s.angle): s for s in stock_shapes()}
    trials = _json(trial_path)
    successful = [
        row for row in trials if row["method"] in ("R1", "R2") and row["status"] == "accepted"
    ]
    if not successful:
        return
    row = max(
        successful,
        key=lambda r: (
            r["method"] == "R2",
            r["firstHitAdaptiveShellRecovered"],
            r["inaccessibleRecovered"],
        ),
    )

    def decode(part: dict[str, Any]) -> BrickPlacement:
        return stock[part["partId"], part["rotation"]].place(
            tuple(part["position"]), part["colour"]
        )

    removed = set(map(decode, row["removed"]))
    if not removed <= set(lift(p, -FOUNDATION_HEIGHT) for p in original):
        raise ValueError("Regional example could not be replayed against the frozen poses.")
    bounds = patch_box(row["seed"])
    low, high = bounds / CELL_MM
    local = tuple(
        p
        for p in (lift(p, -FOUNDATION_HEIGHT) for p in original)
        if all(s.start < b and a < s.stop for s, a, b in zip(envelope(p), low, high, strict=True))
    )
    after = (*[part for part in local if part not in removed], *map(decode, row["added"]))
    panel = Image.new("RGB", (2 * PIXELS, PIXELS + LABEL_HEIGHT), "white")
    ink = ImageDraw.Draw(panel)
    camera = camera_for(bounds, VISUAL_VIEWS["perspective"], PIXELS, perspective=True, clip=True)
    for column, (label, parts) in enumerate(
        (("V8.9 before", local), (f"{row['method']} validated regional trial", after))
    ):
        surface, _ = _authentic_visual(
            parts,
            args.ldraw,
            None,
            colour_ids=[REFINEMENT_COLORS_BY_KEY[p.color].color_id for p in parts],
        )
        frame = rasterize(surface.triangles, camera)
        image = shade(
            frame,
            frame_lighting(surface.triangles, frame, camera),
            placement_colours(parts)[surface.part_indices],
        )
        ink.text((column * PIXELS + 6, 5), label, fill="black")
        panel.paste(image, (column * PIXELS, LABEL_HEIGHT))
    panel.save(args.output / "regional-before-and-after.png")


def draw_support_comparison(args: argparse.Namespace, bounds: np.ndarray) -> None:
    panel = Image.new("RGB", (2 * PIXELS, PIXELS + LABEL_HEIGHT), "white")
    ink = ImageDraw.Draw(panel)
    camera = camera_for(bounds, VISUAL_VIEWS["perspective"], PIXELS, perspective=True, clip=True)
    for column, (label, directory) in enumerate(
        (
            ("V8.14 lookahead control", "lookahead-control"),
            ("V8.15 initial layout with planned support", "arm-c/before"),
        )
    ):
        saved = _json(args.output / directory / "canonical-lego-model.json")
        parts = tuple(lift(p, -FOUNDATION_HEIGHT) for p in _saved_placements(saved))
        low, high = bounds / CELL_MM
        local = tuple(
            part
            for part in parts
            if all(
                s.start < b and a < s.stop
                for s, a, b in zip(envelope(part), low, high, strict=True)
            )
        )
        surface, _ = _authentic_visual(
            local,
            args.ldraw,
            None,
            colour_ids=[REFINEMENT_COLORS_BY_KEY[p.color].color_id for p in local],
        )
        frame = rasterize(surface.triangles, camera)
        image = shade(
            frame,
            frame_lighting(surface.triangles, frame, camera),
            placement_colours(local)[surface.part_indices],
        )
        ink.text((column * PIXELS + 6, 5), label, fill="black")
        panel.paste(image, (column * PIXELS, LABEL_HEIGHT))
    panel.save(args.output / "support-before-and-after.png")
