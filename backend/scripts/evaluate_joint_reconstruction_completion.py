"""Evaluate original saved smoke poses against the preserved analytic roofs."""

import json
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

from app.conversion import specialised_reconstruction as nominal
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
from scripts.run_catalogue_milestone_5a import authentic_mesh, stock, target_prism

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1a-completion"


def main() -> None:
    original = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1a/results.json").read_text()
    )
    forced = json.loads((OUT / "diagnostics.json").read_text())["forced_incline"]
    forced.update({"fixture": "incline", "arm": "forced"})
    results = []
    for row in original + [forced]:
        fixture = row["fixture"]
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
        roof = ((0.0, 3.0), (2.0, 3.0)) if fixture == "flat" else ((0.0, 1.5), (2.0, 3.5))
        box = trimesh.creation.box(
            extents=(16, 8, 3.2), transform=trimesh.transformations.translation_matrix((8, 4, 1.6))
        )
        source = np.concatenate((box.triangles, target_prism(roof, 1)))
        nominal_mesh = np.concatenate([nominal.placement_triangles(p) for p in poses])
        authored_mesh = authentic_mesh(poses)
        views = {}
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(np.asarray(((0, 0, 0), (16, 8, 19.2))), axes, 160)
            reference = rasterize(source, camera)
            views[name] = {}
            for label, triangles in (("nominal", nominal_mesh), ("authored", authored_mesh)):
                frame = rasterize(triangles, camera)
                union = reference.visible | frame.visible
                intersection = reference.visible & frame.visible
                views[name][label] = {
                    "depth_loss_mm": float(_loss(reference.depth[union], frame.depth[union]).mean())
                    if union.any()
                    else 0.0,
                    "missing_pixels": int((reference.visible & ~frame.visible).sum()),
                    "excess_pixels": int((frame.visible & ~reference.visible).sum()),
                    "silhouette_iou": float(intersection.sum() / max(1, union.sum())),
                }
                if label == "authored":
                    # Source in red, authored in cyan; white indicates common silhouette.
                    image = np.zeros((*union.shape, 3), dtype=np.uint8)
                    image[reference.visible] = (255, 0, 0)
                    image[frame.visible] |= np.asarray((0, 255, 255), dtype=np.uint8)
                    Image.fromarray(image).save(OUT / f"{fixture}-{row['arm']}-{name}.png")
        results.append({"fixture": fixture, "arm": row["arm"], "views": views})
    (OUT / "fidelity.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("evaluated", len(results), "assemblies")


if __name__ == "__main__":
    main()
