"""Render frozen front-view depth comparisons for completed M9B arms."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import rasterize
from app.conversion.v83_refinement import _loss
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import BASE, ROOT, inputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("duck", "mansion"), required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    _, _, _, _, groups = inputs(args.model, freeze, diagnostics)
    records = {}
    for arm in "abcd":
        path = args.results / f"{args.model}-{arm}" / "result.json"
        if not path.exists():
            continue
        record = json.loads(path.read_text())
        if record["finalAudit"] != "passed":
            raise ValueError("Cannot visualize a result without a passed final audit")
        records[arm] = tuple(
            BrickPlacement(
                PART_BY_ID[row["partId"]],
                GridPosition(*row["position"]),
                row["rotation"],
                row["colour"],
            )
            for row in record["result"]["finalPlacements"]
        )
    meshes = {arm: authentic_mesh(parts) for arm, parts in records.items()}
    args.output.mkdir(parents=True, exist_ok=False)
    for group_index, key in ((3, "whole-front"), (2, "region-2-front")):
        view = groups[group_index][key]
        source = view.source
        frames = [source] + [
            rasterize(meshes[arm], view.camera) if arm in meshes else None for arm in "abcd"
        ]
        all_depths = np.concatenate(
            [frame.depth[frame.visible] for frame in frames if frame is not None]
        )
        low, high = np.percentile(all_depths, [1, 99])
        height, width = source.depth.shape
        canvas = Image.new("RGB", (width * 5, 2 * height + 36), "white")
        draw = ImageDraw.Draw(canvas)
        for index, (frame, label) in enumerate(
            zip(frames, ("source", "A", "B", "C", "D"), strict=True)
        ):
            if frame is None:
                draw.text((index * width + 2, 2), f"{label}: incomplete", fill="black")
                continue
            pixels = np.zeros((height, width, 3), dtype=np.uint8)
            shade = np.clip(
                (high - frame.depth[frame.visible]) / max(high - low, 1e-9) * 220 + 25, 25, 245
            ).astype(np.uint8)
            pixels[frame.visible] = shade[:, None]
            canvas.paste(Image.fromarray(pixels), (index * width, 18))
            draw.text((index * width + 2, 2), label, fill="black")
            if index:
                union = source.visible | frame.visible
                loss = np.zeros(source.depth.shape)
                loss[union] = _loss(source.depth[union], frame.depth[union])
                pixels = np.zeros((height, width, 3), dtype=np.uint8)
                pixels[:, :, 0] = np.clip(loss / 20 * 255, 0, 255).astype(np.uint8)
                pixels[:, :, 1] = np.clip((1 - loss / 20) * 160, 0, 160).astype(np.uint8) * union
                canvas.paste(Image.fromarray(pixels), (index * width, height + 36))
        draw.text((2, height + 20), "error (20 mm saturation)", fill="black")
        canvas.save(args.output / f"{key}.png")


if __name__ == "__main__":
    main()
