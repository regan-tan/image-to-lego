"""Render fixed baseline depth comparisons into a fresh private directory."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.v8_visuals import rasterize
from app.conversion.v83_refinement import _loss
from scripts import run_catalogue_milestone_6ap2_pilot as pilot


def compare(source, reconstruction):
    """Summarize visible rays; depth differences exclude silhouette-only rays."""
    both = source.visible & reconstruction.visible
    missing = source.visible & ~reconstruction.visible
    excess = reconstruction.visible & ~source.visible
    delta = reconstruction.depth[both] - source.depth[both]
    return {
        "commonRays": int(both.sum()),
        "missingRays": int(missing.sum()),
        "excessRays": int(excess.sum()),
        "commonMeanAbsoluteDepthMm": float(np.abs(delta).mean()) if delta.size else None,
        "commonReconstructionFartherRays": int((delta > 0).sum()),
        "commonReconstructionNearerRays": int((delta < 0).sum()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (pilot.ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((pilot.BASE / "fine-intersections.json").read_text())
    records = {}
    for model, keys in {
        "duck": ("region-1-opposite-side", "region-2-front", "whole-front"),
        "mansion": ("region-0-front", "region-2-side", "whole-top"),
    }.items():
        _, parts, _, _, groups = pilot.inputs(model, freeze, diagnostics)
        mesh = pilot.authentic_mesh(parts)
        for key in keys:
            group = int(key.split("-")[1]) if key.startswith("region-") else 3
            view = groups[group][key]
            source = view.source
            result = rasterize(mesh, view.camera)
            records[f"{model}/{key}"] = compare(source, result)
            depths = np.concatenate((source.depth[source.visible], result.depth[result.visible]))
            lo, hi = np.percentile(depths, [1, 99])
            panels = []
            for frame in (source, result):
                pixels = np.zeros((*frame.depth.shape, 3), dtype=np.uint8)
                shade = np.clip(
                    (hi - frame.depth[frame.visible]) / max(hi - lo, 1e-9) * 220 + 25, 25, 245
                ).astype(np.uint8)
                pixels[frame.visible] = shade[:, None]
                panels.append(Image.fromarray(pixels))
            union = source.visible | result.visible
            loss = np.zeros(source.depth.shape)
            loss[union] = _loss(source.depth[union], result.depth[union])
            pixels = np.zeros((*loss.shape, 3), dtype=np.uint8)
            pixels[:, :, 0] = np.clip(loss / 20 * 255, 0, 255).astype(np.uint8)
            pixels[:, :, 1] = np.clip((1 - loss / 20) * 160, 0, 160).astype(np.uint8) * union
            panels.append(Image.fromarray(pixels))
            height, width = source.depth.shape
            image = Image.new("RGB", (width * 3, height + 24), "white")
            draw = ImageDraw.Draw(image)
            for index, (panel, label) in enumerate(
                zip(
                    panels,
                    ("source depth", "authored depth", "error (20 mm saturation)"),
                    strict=True,
                )
            ):
                image.paste(panel, (index * width, 24))
                draw.text((index * width + 2, 4), label, fill="black")
            image.save(args.output / f"{model}-{key}.png")
    (args.output / "depth-summary.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
