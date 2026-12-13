"""Freeze exploratory frames and attempt the existing sequential path offline."""

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path
from time import monotonic

import numpy as np
from PIL import Image

from app.conversion import experimental_assembly as mech
from app.conversion import specialised_reconstruction as nominal
from app.conversion.packing_v8 import pack_volume
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
from app.conversion.v85_foundation import build_foundation
from scripts.evaluate_joint_reconstruction_m11b1b import source_mesh
from scripts.prepare_independent_baseline import residual_values, select_regions
from scripts.run_catalogue_milestone_5a import authentic_mesh, stock
from scripts.run_geometry_first_v812 import PACKING_LIMIT

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1b"
OUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1c/run"
NAMES = ("incline", "curve", "diagonal", "flat")
MAX_TRIANGLES = 100_000
MAX_FRAMES = 100
PIXELS = 160
DEADLINE_SECONDS = 120


def diagonal_mesh() -> np.ndarray:
    triangles = []

    def tri(a, b, c):
        triangles.append((a, b, c))

    def quad(a, b, c, d):
        tri(a, b, c)
        tri(a, c, d)

    # z=3 for x+y<4; z=1 elsewhere. Coordinates are studs/plates.
    quad((0, 0, 3), (4, 0, 3), (2, 2, 3), (0, 2, 3))
    tri((4, 0, 1), (4, 2, 1), (2, 2, 1))
    quad((0, 2, 0), (4, 2, 0), (4, 0, 0), (0, 0, 0))
    quad((0, 0, 0), (4, 0, 0), (4, 0, 3), (0, 0, 3))
    quad((4, 0, 0), (4, 2, 0), (4, 2, 1), (4, 0, 1))
    quad((4, 2, 0), (2, 2, 0), (2, 2, 1), (4, 2, 1))
    quad((2, 2, 0), (0, 2, 0), (0, 2, 3), (2, 2, 3))
    quad((0, 2, 0), (0, 0, 0), (0, 0, 3), (0, 2, 3))
    quad((4, 0, 1), (2, 2, 1), (2, 2, 3), (4, 0, 3))
    return np.asarray(triangles, dtype=float) * (8, 8, 3.2)


def decode(row):
    return tuple(
        stock(
            p["brick_type"]["part_id"],
            x=p["position"]["x"],
            y=p["position"]["y"],
            z=p["position"]["z"],
            angle=p["orientation_degrees"],
        )
        for p in row["placements"]
    )


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def main() -> None:
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name", default="run")
    name = parser.parse_args().run_name
    if not name or not all(c.isalnum() or c in "-_" for c in name):
        raise ValueError("run name must contain only letters, digits, hyphens or underscores")
    OUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1c" / name
    start = monotonic()
    OUT.mkdir(parents=True, exist_ok=False)
    old_bytes = (OLD / "results.json").read_bytes()
    old = json.loads(old_bytes)
    protocol_bytes = (OLD / "protocol.json").read_bytes()
    protocol = json.loads(protocol_bytes)
    sources = {name: diagonal_mesh() if name == "diagonal" else source_mesh(name) for name in NAMES}
    if len(sources) * len(ORTHOGRAPHIC_VIEWS) > MAX_FRAMES or any(
        len(m) > MAX_TRIANGLES for m in sources.values()
    ):
        raise ValueError("source evaluation limit")
    arrays = {}
    cameras = {}
    for name, mesh in sources.items():
        arrays[name + "-mesh"] = mesh
        for view, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(np.asarray(((0, 0, 0), (32, 16, 12.8))), axes, PIXELS)
            frame = rasterize(mesh, camera)
            arrays[f"{name}-{view}-depth"] = frame.depth
            arrays[f"{name}-{view}-visible"] = frame.visible
            cameras[view] = {
                "center": camera.center.tolist(),
                "basis": camera.basis.tolist(),
                "pixelsPerMm": camera.pixels_per_mm,
                "size": camera.size,
                "distance": camera.distance,
            }
            if monotonic() - start > DEADLINE_SECONDS:
                raise TimeoutError("source evaluation deadline")
    np.savez_compressed(OUT / "source-frames.npz", **arrays)
    frozen = {
        "definitions": {
            "incline": "z < 1 + 0.625*x",
            "curve": "z < 1 + 2.5*sqrt(1-((x-4)/4)^2)",
            "diagonal": "z < 3 if x+y < 4 else z < 1",
            "flat": "z < 3",
        },
        "domain": protocol["domain"],
        "foundation": protocol["foundation"],
        "partCap": protocol["cap"],
        "permissions": "all 4x2x4 cells",
        "protected": [],
        "units": "8mm/stud, 3.2mm/plate",
        "sourceMeshHashes": {k: digest(v.tobytes()) for k, v in sources.items()},
        "sourceFramesSha256": digest((OUT / "source-frames.npz").read_bytes()),
        "cameras": cameras,
        "poseHashes": {
            f"{r['fixture']}-{r['arm']}": digest(
                json.dumps(r["placements"], sort_keys=True).encode()
            )
            for r in old
        },
        "originalResultsSha256": digest(old_bytes),
        "protocolSha256": digest(protocol_bytes),
        "evaluatorSha256": digest(Path(__file__).read_bytes()),
        "priorEvaluatorSha256": digest(
            (ROOT / "backend/scripts/evaluate_joint_reconstruction_m11b1b.py").read_bytes()
        ),
        "bounds": {
            "maxTriangles": MAX_TRIANGLES,
            "maxFrames": MAX_FRAMES,
            "pixels": PIXELS,
            "seconds": DEADLINE_SECONDS,
        },
    }
    (OUT / "freeze.json").write_text(json.dumps(frozen, indent=2), encoding="utf-8")
    # No J2 action is taken until the source frames and freeze are saved.
    results = []
    for row in old:
        poses = decode(row)
        state = mech.Assembly.build(poses, np.ones((4, 2, 4), bool), frozenset(), 8, mech.Work())
        state.audit(8, mech.Work())
        if len(state.groups) != 1:
            raise ValueError("joint assembly disconnected")
        models = {
            "nominal": np.concatenate([nominal.placement_triangles(p) for p in poses]),
            "authored": authentic_mesh(poses),
        }
        if any(len(m) > MAX_TRIANGLES for m in models.values()):
            raise ValueError("assembly evaluation triangle limit")
        views = {}
        for view, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(np.asarray(((0, 0, 0), (32, 16, 12.8))), axes, PIXELS)
            ref = rasterize(sources[row["fixture"]], camera)
            views[view] = {}
            for kind, mesh in models.items():
                frame = rasterize(mesh, camera)
                union = ref.visible | frame.visible
                loss = _loss(ref.depth[union], frame.depth[union])
                views[view][kind] = {
                    "sum": float(loss.sum()),
                    "rays": int(union.sum()),
                    "depth": float(loss.sum() / max(1, union.sum())),
                    "missing": int((ref.visible & ~frame.visible).sum()),
                    "excess": int((frame.visible & ~ref.visible).sum()),
                    "iou": float((ref.visible & frame.visible).sum() / max(1, union.sum())),
                }
                if kind == "authored":
                    image = np.zeros((*union.shape, 3), dtype=np.uint8)
                    image[ref.visible] = (255, 0, 0)
                    image[frame.visible] |= np.asarray((0, 255, 255), dtype=np.uint8)
                    Image.fromarray(image).save(OUT / f"{row['fixture']}-{row['arm']}-{view}.png")
        pooled = {
            kind: sum(v[kind]["sum"] for v in views.values())
            / max(1, sum(v[kind]["rays"] for v in views.values()))
            for kind in models
        }
        results.append(
            {
                "fixture": row["fixture"],
                "arm": row["arm"],
                "primary": row["primary"],
                "partCount": len(poses),
                "audit": "passed",
                "pooled": pooled,
                "views": views,
            }
        )
        if monotonic() - start > DEADLINE_SECONDS:
            raise TimeoutError("joint evaluation deadline")
    (OUT / "joint-evaluation.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    # Existing B1 source-region selection requires three separated residual regions.
    controls = []
    black = REFINEMENT_COLORS_BY_KEY["black"]
    for name in NAMES:
        t0 = monotonic()
        record = {"fixture": name, "status": "incomplete"}
        try:
            samples = set(map(tuple, protocol["targets"][name]))
            demand = np.asarray(
                [
                    [
                        [(4 * x + 2, 4 * y + 2, 4 * z + 2) in samples for z in range(4)]
                        for y in range(2)
                    ]
                    for x in range(4)
                ],
                dtype=bool,
            )
            base = stock("3020")
            packed = pack_volume(
                demand,
                permission=np.ones((4, 2, 4), bool),
                max_parts=8,
                max_operations=PACKING_LIMIT,
                volume_first=True,
                reserved=(base,),
            )
            parts = tuple(
                p
                if p == base
                else replace(
                    p,
                    color=black.key,
                    color_id=black.color_id,
                    color_name=black.name,
                    color_hex=black.hex,
                )
                for p in packed.placements
            )
            record.update(
                packingStop=packed.stop_reason,
                packingOperations=packed.operations,
                placements=[
                    {
                        "id": p.brick_type.part_id,
                        "position": asdict(p.position),
                        "rotation": p.orientation_degrees,
                    }
                    for p in parts
                ],
            )
            if base not in parts:
                raise ValueError("fixed foundation not preserved")
            state = mech.Assembly.build(
                parts, np.ones((4, 2, 4), bool), frozenset(), 8, mech.Work()
            )
            state.audit(8, mech.Work())
            if len(state.groups) != 1:
                raise ValueError("packed assembly disconnected")
            record["packingAudit"] = "passed"
            scores = np.zeros((4, 2, 4, 2), dtype=float)
            built = np.concatenate([nominal.placement_triangles(p) for p in parts])
            for axes in ORTHOGRAPHIC_VIEWS.values():
                camera = camera_for(np.asarray(((0, 0, 0), (32, 16, 12.8))), axes, PIXELS)
                source = rasterize(sources[name], camera)
                assembly = rasterize(built, camera)
                for kind, frame, other, mesh in (
                    (0, source, assembly, sources[name]),
                    (1, assembly, source, built),
                ):
                    values = residual_values(frame, other)
                    keep = values[frame.visible] > 0
                    if not keep.any():
                        continue
                    points = np.einsum(
                        "ij,ijk->ik", frame.weights[keep], mesh[frame.face[frame.visible][keep]]
                    )
                    cells = np.floor(points / (8, 8, 3.2)).astype(int)
                    inside = ((cells >= 0) & (cells < (4, 2, 4))).all(axis=1)
                    np.maximum.at(
                        scores[..., kind],
                        tuple(cells[inside].T),
                        values[frame.visible][keep][inside],
                    )
            regions = select_regions(scores)
            record["regions"] = regions
            record["reason"] = "B1 execution not yet connected"
        except (ValueError, mech.WorkLimit) as exc:
            record["reason"] = f"{type(exc).__name__}: {exc}"
        record["seconds"] = monotonic() - t0
        controls.append(record)
        (OUT / "j2-attempts.json").write_text(json.dumps(controls, indent=2), encoding="utf-8")
    test_foundation = build_foundation(
        AssemblyIndex.build((stock("3020"),), np.ones((4, 2, 4), bool), expanded=True),
        8,
        max_footprint_cells=56,
        consolidate_bonds=True,
    )
    print(
        "V8.18 generated foundation:",
        [(p.brick_type.part_id, p.position.z) for p in test_foundation.placements],
    )
    for record in controls:
        print(record["fixture"], record["status"], record.get("reason"))
    print("diagonal", [(r["arm"], r["pooled"]) for r in results if r["fixture"] == "diagonal"])


if __name__ == "__main__":
    main()
