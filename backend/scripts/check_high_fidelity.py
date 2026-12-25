"""Run the worker's converter and artifact serializer against a local GLB."""

import argparse
import json
from collections import Counter
from io import BytesIO
from pathlib import Path
from time import perf_counter

import numpy as np
import trimesh
from PIL import Image, ImageDraw

from app.conversion import core
from app.conversion.experimental_assembly import Assembly, HistoricalProtection, Work
from app.conversion.geometry_first_v8 import classify_volume, prepare_source
from app.conversion.high_fidelity import MAX_SAMPLING_WORK
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.physical_geometry import colliding_placement_pairs
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from app.conversion.v8_visuals import camera_for, frame_lighting, rasterize, shade
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_palette import PALETTE
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import COLOR_DISTANCE_MM, ORTHOGRAPHIC_VIEWS, delta_e, lab
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, build_foundation, lift
from app.conversion.v812_planning import adaptive_shell, measure_features
from app.workers.conversion_worker import serialize_lego_model
from scripts.export_canonical_glb import readback
from scripts.run_geometry_first_v89 import _peak_working_set_bytes

COMPARISON_WIDTH_STUDS = 32


def write(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def audit_high_fidelity(raw: bytes, model: core.LegoModel, cap: int) -> dict:
    source = prepare_source(raw, width_studs=model.metadata.grid_size.width_studs)
    volume = classify_volume(source, MAX_SAMPLING_WORK)
    shell, permission, _ = adaptive_shell(volume, measure_features(source, volume))
    subject = tuple(
        lift(p, -FOUNDATION_HEIGHT) for p in model.placements if p.position.z >= FOUNDATION_HEIGHT
    )
    index = AssemblyIndex.build(subject, permission, expanded=True)
    foundation = build_foundation(index, cap, consolidate_bonds=True)
    actual_base = {p for p in model.placements if p.position.z < FOUNDATION_HEIGHT}
    base_poses = {(p.brick_type.part_id, p.position, p.orientation_degrees) for p in actual_base}
    if base_poses != {
        (p.brick_type.part_id, p.position, p.orientation_degrees) for p in foundation.placements
    }:
        raise ValueError("Saved assembly foundation differs from the fresh reconstruction.")
    sx, sy, sz = permission.shape
    width, depth, height = foundation.permission.shape
    allowed = np.zeros((width, depth, sz + height), dtype=bool)
    allowed[:sx, :sy, height:] = permission
    allowed[:, :, :height] = foundation.permission
    protection = HistoricalProtection.create(shell.hollow, model.placements, frozenset())
    state = Assembly.build(
        model.placements, allowed, frozenset(), cap, Work(), historical=protection
    )
    state.audit(cap, Work())
    if len(state.grounded) != model.part_count or len(state.groups) != 1:
        raise ValueError(
            "Independent review found ungrounded placements or disconnected components."
        )
    return {
        "grounded": len(state.grounded),
        "components": len(state.groups),
        "supportEdges": len(state.edges),
        "cavityCells": int(shell.hollow.sum()),
        "cavityExceptions": len(protection.exceptions),
        "bodyAndStudCollisionAudit": "passed",
        "permissionAndDependencyAudit": "passed",
    }


def convert(raw: bytes, destination: Path, mode: str, target: int, cap: int) -> None:
    destination.mkdir(parents=True)
    high = mode == "high-fidelity"
    start = perf_counter()
    settings = core.ConversionSettings(
        target_parts=cap if high else target,
        algorithm_version=core.HIGH_FIDELITY_V8 if high else core.SURFACE_GRID_V4,
        max_parts=cap if high else None,
    )
    try:
        model = core.convert_glb(raw, settings)
        pack_seconds = perf_counter() - start
        content = serialize_lego_model(model)
    except core.ConversionError as error:
        write(
            destination / "report.json",
            {
                "status": "failed",
                "reason": str(error),
                "sourceSha256": core.sha256(raw).hexdigest(),
                "maxParts": settings.max_parts,
                "workerComputeSeconds": perf_counter() - start,
                "workerComputePeakBytes": _peak_working_set_bytes(),
            },
        )
        raise SystemExit(str(error)) from error
    job_seconds = perf_counter() - start
    peak = _peak_working_set_bytes()
    (destination / "lego-model.json").write_bytes(content)
    artifact = json.loads(content)
    placements = artifact["placements"]
    guide = artifact["instructionGuide"]
    seen = []
    for step in guide["steps"]:
        if [p["placementIndex"] for p in step["placements"]] != step["placementIndices"]:
            raise ValueError("Instruction indices and placements differ.")
        for row in step["placements"]:
            index = row["placementIndex"]
            seen.append(index)
            if any(
                placements[index][key] != row[key]
                for key in ("position", "orientationDegrees", "partId", "colorId")
            ):
                raise ValueError("Instruction pose differs from the model.")
    if sorted(seen) != list(range(len(placements))):
        raise ValueError("Instructions must cover every model placement exactly once.")
    counts = Counter((p["partId"], p["colorId"]) for p in placements)
    inventory = [{"partId": p, "colorId": c, "quantity": n} for (p, c), n in sorted(counts.items())]
    write(destination / "inventory.json", {"totalParts": sum(counts.values()), "parts": inventory})
    write(destination / "layer-instructions.json", guide)

    # V4 needs an offline adapter. Verify V8 against its exact published representation.
    if not high:
        artifact["metadata"]["placementRepresentation"] = "canonical-upright-v1"
        for part in placements:
            part["ldrawId"] = PART_BY_ID[part["partId"]].ldraw_id
    ldraw = canonical_ldraw_export(artifact)
    glb = canonical_glb_export(artifact)
    (destination / "assembly.ldr").write_text(ldraw, encoding="utf-8")
    (destination / "assembly.glb").write_bytes(glb)
    scene = trimesh.load_scene(BytesIO(glb), file_type="glb", process=False)
    export_audit, _ = readback(artifact, scene, ldraw)
    audit = (
        audit_high_fidelity(raw, model, cap)
        if high
        else {"bodyCollisionPairs": len(colliding_placement_pairs(model.placements))}
    )
    write(
        destination / "report.json",
        {
            "partCount": model.part_count,
            "grid": artifact["metadata"]["gridSize"],
            "highFidelity": artifact["metadata"].get("highFidelity"),
            "sourceSha256": model.metadata.source_sha256,
            "targetParts": settings.target_parts,
            "maxParts": settings.max_parts,
            "conversionSeconds": pack_seconds,
            "workerComputeSeconds": job_seconds,
            "workerComputePeakBytes": peak,
            "connectors": artifact["metadata"]["buildability"],
            "independentAudit": audit,
            "instructionSteps": len(guide["steps"]),
            "exportAudit": export_audit,
        },
    )


def compare(raw: bytes, folder: Path, baseline: Path | None = None) -> None:
    source = prepare_source(raw, width_studs=COMPARISON_WIDTH_STUDS, source_color=True)
    offset = np.array((0, 0, FOUNDATION_HEIGHT * core.PLATE_HEIGHT_MM))
    meshes = {"Source": source.vertices_mm[source.faces] + offset}
    face_colors = {"Source": np.array([191] * 3)}
    palette = {color.ldraw_code: color.rgb for color in PALETTE}
    modes = {mode: folder / mode for mode in ("standard", "high-fidelity")}
    if baseline is not None:
        modes = {"v8-baseline": baseline, **modes}
        baseline_report = json.loads((baseline / "report.json").read_text())
        current_report = json.loads((modes["high-fidelity"] / "report.json").read_text())
        if baseline_report["maxParts"] != current_report["maxParts"]:
            raise ValueError("V8 comparisons require matching piece caps.")
    for mode, path in modes.items():
        if mode == "standard" and not (path / "report.json").is_file():
            continue
        report = json.loads((path / "report.json").read_text())
        if report["sourceSha256"] != core.sha256(raw).hexdigest():
            raise ValueError("The comparison must use the source from each conversion.")
        if report.get("status") == "failed":
            continue
        scene = trimesh.load_scene(path / "assembly.glb", process=False)
        triangle_batches = []
        color_batches = []
        for node in scene.graph.nodes_geometry:
            transform, geometry_name = scene.graph[node]
            mesh = scene.geometry[geometry_name]
            vertices = trimesh.transform_points(mesh.vertices, transform)
            triangle_batches.append(vertices[mesh.faces][..., [0, 2, 1]] * (1000, -1000, 1000))
            color_code = int(mesh.visual.material.name.removeprefix("ldraw:"))
            color_batches.append(np.broadcast_to(palette[color_code], (len(mesh.faces), 3)))
        triangles = np.concatenate(triangle_batches)
        native_width = report["grid"]["widthStuds"]
        if mode == "standard":
            triangles *= COMPARISON_WIDTH_STUDS / max(1, native_width - 1)
        else:
            # Align the source origin at the top of the foundation in each model.
            triangles = (triangles - offset) * (COMPARISON_WIDTH_STUDS / native_width)
        triangles += offset
        meshes[mode] = triangles
        face_colors[mode] = np.concatenate(color_batches)
    box = np.array(
        (
            np.min([mesh.min(axis=(0, 1)) for mesh in meshes.values()], axis=0),
            np.max([mesh.max(axis=(0, 1)) for mesh in meshes.values()], axis=0),
        )
    )
    size = 400
    heading = 24
    results: dict[str, dict] = {mode: {} for mode in meshes if mode != "Source"}
    color_errors: dict[str, list[np.ndarray]] = {mode: [] for mode in results}
    for view, axes in ORTHOGRAPHIC_VIEWS.items():
        camera = camera_for(box, axes, size)
        source_frame = rasterize(meshes["Source"], camera)
        canvas = Image.new("RGB", (len(meshes) * size, heading + 2 * size), "#eeeeee")
        draw = ImageDraw.Draw(canvas)
        for column, (mode, mesh) in enumerate(meshes.items()):
            frame = source_frame if mode == "Source" else rasterize(mesh, camera)
            draw.text((column * size + 8, 4), mode, fill="black")
            image = shade(
                frame,
                frame_lighting(mesh, frame, camera),
                face_colors[mode],
                source.appearance if mode == "Source" else None,
            )
            canvas.paste(image, (column * size, heading))
            if mode == "Source":
                draw.multiline_text(
                    (8, heading + size + 8), "Blue missing\nRed excess", fill="black"
                )
                continue
            shared = source_frame.visible & frame.visible
            missing = source_frame.visible & ~frame.visible
            excess = frame.visible & ~source_frame.visible
            union = source_frame.visible | frame.visible
            rays = int(union.sum())
            results[mode][view] = {
                "lossSumMmRays": float(_loss(source_frame.depth[union], frame.depth[union]).sum()),
                "rays": rays,
                "iou": int(shared.sum()) / max(1, rays),
                "missing": int(missing.sum()),
                "excess": int(excess.sum()),
            }
            near = shared.copy()
            near[shared] = (
                np.abs(source_frame.depth[shared] - frame.depth[shared]) <= COLOR_DISTANCE_MM
            )
            if source.appearance is not None and near.any():
                source_rgb = source.appearance.sample(
                    source_frame.face[near], source_frame.weights[near[source_frame.visible]]
                )
                if source_rgb is not None:
                    lego_rgb = face_colors[mode][frame.face[near]]
                    color_errors[mode].append(delta_e(lab(source_rgb), lab(lego_rgb)))
            overlay = np.full((size, size, 3), 20, dtype=np.uint8)
            overlay[shared], overlay[missing], overlay[excess] = (
                (160, 160, 160),
                (40, 90, 220),
                (220, 60, 60),
            )
            canvas.paste(Image.fromarray(overlay), (column * size, heading + size))
        canvas.save(folder / f"{view}.png")
    summary = {}
    for mode, views in results.items():
        errors = np.concatenate(color_errors[mode]) if color_errors[mode] else np.array([])
        summary[mode] = {
            "authoredDepthLossMm": sum(v["lossSumMmRays"] for v in views.values())
            / sum(v["rays"] for v in views.values()),
            "meanSilhouetteIoU": sum(v["iou"] for v in views.values()) / len(views),
            "missing": sum(v["missing"] for v in views.values()),
            "excess": sum(v["excess"] for v in views.values()),
            "sourceAppearance": source.appearance.status if source.appearance else None,
            "colorSampleCount": len(errors),
            "meanCiede2000": float(errors.mean()) if len(errors) else None,
            "p95Ciede2000": float(np.percentile(errors, 95)) if len(errors) else None,
            "views": views,
        }
    write(folder / "comparison.json", summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("standard", "high-fidelity", "compare"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--standard-target", type=int, default=300)
    parser.add_argument("--max-parts", type=int, default=core.HIGH_FIDELITY_MAX_PARTS)
    parser.add_argument(
        "--v8-baseline", type=Path, help="Saved V8 report and authored GLB directory."
    )
    args = parser.parse_args()
    raw = args.source.read_bytes()
    if args.mode == "compare":
        compare(raw, args.output, args.v8_baseline)
    else:
        convert(raw, args.output / args.mode, args.mode, args.standard_target, args.max_parts)


if __name__ == "__main__":
    main()
