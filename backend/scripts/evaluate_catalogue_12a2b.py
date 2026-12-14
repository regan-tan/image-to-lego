"""Evaluate audited corrective Lantern results against sealed whole-view frames."""

import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import geometry
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import Frame, camera_for, rasterize
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
from scripts.run_catalogue_milestone_5a import authentic_mesh

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/catalog-expansion/milestone-12a/m12a2b"


def main() -> None:
    protocol = json.loads((OUT / "protocol.json").read_text())
    model_name = sys.argv[1] if len(sys.argv) > 1 else "lantern"
    info = protocol["originalProtocol"]["models"][model_name]
    destination = OUT if model_name == "lantern" else OUT / model_name
    folder = Path(info["folder"])
    frames_path = folder / "source-frames.npz"
    if hashlib.sha256(frames_path.read_bytes()).hexdigest() != info["inputs"]["source-frames.npz"]:
        raise ValueError("frozen source frames changed")
    evidence = json.loads((folder / "evidence.json").read_text())
    arms = [json.loads((destination / f"{name}.json").read_text()) for name in ("R0-P", "R1-P")]
    if any(
        arm["audit"] != "passed" or arm["termination"] not in ("complete", "uncovered target cells")
        for arm in arms
    ):
        raise ValueError("Pair is not mechanically comparable")
    reports = {}
    with np.load(frames_path, allow_pickle=False) as archive:
        for label, arm in zip(("R0-P", "R1-P"), arms, strict=True):
            start = perf_counter()
            parts = tuple(
                BrickPlacement(
                    PART_BY_ID[p["partId"]],
                    GridPosition(*p["position"]),
                    p["rotation"],
                    p["colour"],
                )
                for p in arm["poses"]
            )
            meshes = {
                "nominal": np.concatenate([geometry(p).triangles for p in parts]),
                "authored": authentic_mesh(parts),
            }
            metrics = {}
            for kind, mesh in meshes.items():
                views = {}
                for name, axes in ORTHOGRAPHIC_VIEWS.items():
                    key = "whole-" + name
                    camera_data = next(x for x in evidence["cameras"] if x["key"] == key)
                    camera = camera_for(np.asarray(camera_data["boundsMm"]), axes, 400)
                    if (
                        camera.center.tolist() != camera_data["center"]
                        or camera.basis.tolist() != camera_data["basis"]
                        or camera.pixels_per_mm != camera_data["pixelsPerMm"]
                    ):
                        raise ValueError("frozen camera mismatch")
                    source = Frame(
                        archive[key + "-depth"], archive[key + "-face"], archive[key + "-weights"]
                    )
                    frame = rasterize(mesh, camera)
                    union = source.visible | frame.visible
                    loss = float(_loss(source.depth[union], frame.depth[union]).sum())
                    rays = int(union.sum())
                    views[name] = {
                        "lossSum": loss,
                        "rays": rays,
                        "missing": int((source.visible & ~frame.visible).sum()),
                        "excess": int((frame.visible & ~source.visible).sum()),
                        "iou": int((source.visible & frame.visible).sum()) / max(1, rays),
                    }
                    if kind == "authored":
                        image = np.full((400, 1200, 3), 245, np.uint8)
                        image[:, :400][source.visible] = (70, 120, 170)
                        image[:, 400:800][frame.visible] = (70, 120, 170)
                        image[:, 800:][source.visible & frame.visible] = (160, 160, 160)
                        image[:, 800:][source.visible & ~frame.visible] = (220, 60, 60)
                        image[:, 800:][frame.visible & ~source.visible] = (40, 90, 220)
                        Image.fromarray(image).save(
                            destination / f"{model_name}-{label}-{name}.png"
                        )
                metrics[kind] = {
                    "views": views,
                    "pooledMeanDepthLoss": sum(v["lossSum"] for v in views.values())
                    / max(1, sum(v["rays"] for v in views.values())),
                }
            metrics["seconds"] = perf_counter() - start
            reports[label] = metrics
    (destination / f"{model_name}-fidelity.json").write_text(json.dumps(reports, indent=2) + "\n")
    print(json.dumps(reports), flush=True)


if __name__ == "__main__":
    main()
