"""Render frozen source and authored assembly depth comparisons for each region."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import rasterize
from app.conversion.v83_refinement import _loss
from scripts.replay_independent_baseline import load_baseline
from scripts.run_catalogue_milestone_5a import authentic_mesh


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seal", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("model")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    seal = json.loads(args.seal.read_text(encoding="utf-8-sig"))
    _, state, _, groups = load_baseline(seal, args.model)
    meshes = {"A": authentic_mesh(tuple(state.placements.values()))}
    labels = {"A": "A: baseline"}
    for arm in "BCD":
        path = args.results / f"{args.model}-{arm}" / "result.json"
        if not path.is_file():
            continue
        record = json.loads(path.read_text())
        if record.get("status") != "complete" or record.get("audit") != "passed":
            continue
        parts = tuple(
            BrickPlacement(
                PART_BY_ID[row["partId"]],
                GridPosition(*row["position"]),
                row["rotation"],
                row["colour"],
            )
            for row in record["result"]["finalPlacements"]
        )
        meshes[arm] = authentic_mesh(parts)
        selected = record.get("selectedSpecialised", [])
        labels[arm] = f"{arm}: {len(selected)} specialised"
    args.output.mkdir(parents=True, exist_ok=False)
    for group_index, key in [
        (3, "whole-front"),
        (0, "region-0-front"),
        (1, "region-1-front"),
        (2, "region-2-front"),
    ]:
        view = groups[group_index][key]
        source = view.source
        frames = [source] + [
            rasterize(meshes[arm], view.camera) if arm in meshes else None for arm in "ABCD"
        ]
        depths = np.concatenate(
            [f.depth[f.visible] for f in frames if f is not None and f.visible.any()]
        )
        low, high = np.percentile(depths, [1, 99])
        height, width = source.depth.shape
        canvas = Image.new("RGB", (width * 5, 2 * height + 40), "white")
        draw = ImageDraw.Draw(canvas)
        for index, (frame, arm) in enumerate(
            zip(frames, ("source", "A", "B", "C", "D"), strict=True)
        ):
            if frame is None:
                draw.text((index * width + 2, 2), f"{arm}: incomplete", fill="black")
                continue
            image = np.zeros((height, width, 3), dtype=np.uint8)
            shade = np.clip(
                (high - frame.depth[frame.visible]) / max(high - low, 1e-9) * 220 + 25, 25, 245
            ).astype(np.uint8)
            image[frame.visible] = shade[:, None]
            canvas.paste(Image.fromarray(image), (index * width, 18))
            draw.text((index * width + 2, 2), labels.get(arm, arm), fill="black")
            if index:
                union = source.visible | frame.visible
                loss = np.zeros(source.depth.shape)
                loss[union] = _loss(source.depth[union], frame.depth[union])
                image = np.zeros((height, width, 3), dtype=np.uint8)
                image[:, :, 0] = np.clip(loss / 20 * 255, 0, 255).astype(np.uint8)
                image[:, :, 1] = np.clip((1 - loss / 20) * 160, 0, 160).astype(np.uint8) * union
                canvas.paste(Image.fromarray(image), (index * width, height + 40))
        draw.text((2, height + 23), "Depth error: 20 mm saturation", fill="black")
        canvas.save(args.output / f"{key}.png")


if __name__ == "__main__":
    main()
