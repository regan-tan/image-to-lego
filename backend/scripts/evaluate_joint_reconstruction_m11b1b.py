"""Post-solve exploratory fixed-camera evaluation; not a frozen gate evaluation."""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from app.conversion import specialised_reconstruction as nominal
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
from scripts.run_catalogue_milestone_5a import authentic_mesh, stock

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1b"


def source_mesh(name: str) -> np.ndarray:
    triangles = []

    def quad(a: tuple, b: tuple, c: tuple, d: tuple) -> None:
        triangles.extend(((a, b, c), (a, c, d)))

    def roof(x: float) -> float:
        if name == "incline":
            return 1 + 0.625 * x
        if name == "curve":
            return 1 + 2.5 * math.sqrt(max(0, 1 - ((x - 4) / 4) ** 2))
        return 3.0

    # Piecewise planar approximation at the already specified quarter-stud x samples.
    for i in range(16):
        x0, x1 = i / 4, (i + 1) / 4
        h0, h1 = roof(x0), roof(x1)
        quad((x0, 0, h0), (x1, 0, h1), (x1, 2, h1), (x0, 2, h0))
        quad((x0, 2, 0), (x1, 2, 0), (x1, 0, 0), (x0, 0, 0))
        quad((x0, 0, 0), (x1, 0, 0), (x1, 0, h1), (x0, 0, h0))
        quad((x1, 2, 0), (x0, 2, 0), (x0, 2, h0), (x1, 2, h1))
    quad((0, 2, 0), (0, 0, 0), (0, 0, roof(0)), (0, 2, roof(0)))
    quad((4, 0, 0), (4, 2, 0), (4, 2, roof(4)), (4, 0, roof(4)))
    return np.asarray(triangles) * (8, 8, 3.2)


def main() -> None:
    records = json.loads((OUT / "results.json").read_text())
    output = []
    for row in records:
        if row["fixture"] == "diagonal" or not row["placements"]:
            continue
        poses = tuple(
            stock(
                p["brick_type"]["part_id"],
                x=p["position"]["x"],
                y=p["position"]["y"],
                z=p["position"]["z"],
                angle=p["orientation_degrees"],
            )
            for p in row["placements"]
        )
        source = source_mesh(row["fixture"])
        models = {
            "nominal": np.concatenate([nominal.placement_triangles(p) for p in poses]),
            "authored": authentic_mesh(poses),
        }
        views = {}
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(np.asarray(((0, 0, 0), (32, 16, 12.8))), axes, 160)
            ref = rasterize(source, camera)
            views[name] = {}
            for kind, mesh in models.items():
                frame = rasterize(mesh, camera)
                union = ref.visible | frame.visible
                intersection = ref.visible & frame.visible
                loss = _loss(ref.depth[union], frame.depth[union])
                views[name][kind] = {
                    "loss_sum": float(loss.sum()),
                    "rays": int(union.sum()),
                    "depth_loss_mm": float(loss.sum() / max(1, union.sum())),
                    "missing": int((ref.visible & ~frame.visible).sum()),
                    "excess": int((frame.visible & ~ref.visible).sum()),
                    "iou": float(intersection.sum() / max(1, union.sum())),
                }
                if kind == "authored":
                    image = np.zeros((*union.shape, 3), dtype=np.uint8)
                    image[ref.visible] = (255, 0, 0)
                    image[frame.visible] |= np.asarray((0, 255, 255), dtype=np.uint8)
                    Image.fromarray(image).save(OUT / f"{row['fixture']}-{row['arm']}-{name}.png")
        pooled = {
            kind: sum(v[kind]["loss_sum"] for v in views.values())
            / max(1, sum(v[kind]["rays"] for v in views.values()))
            for kind in models
        }
        output.append(
            {"fixture": row["fixture"], "arm": row["arm"], "pooled_loss_mm": pooled, "views": views}
        )
    (OUT / "posthoc-fidelity.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    for row in output:
        print(row["fixture"], row["arm"], row["pooled_loss_mm"])


if __name__ == "__main__":
    main()
