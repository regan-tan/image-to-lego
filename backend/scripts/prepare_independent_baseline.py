"""Construct and qualify independent-source conventional benchmark pilots."""

import argparse
import hashlib
import json
from collections import Counter
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np

from app.conversion import specialised_reconstruction as special
from app.conversion.core import Axis
from app.conversion.experimental_assembly import Assembly, HistoricalProtection, Work, geometry
from app.conversion.geometry_first_v8 import classify_volume, prepare_source
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_surface import MISSING_RAY_COST_MM, ORTHOGRAPHIC_VIEWS, View
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from app.conversion.v86_shell import DEFAULT_SHELL_MM, plan_shell
from app.conversion.v88_pose import adapt_legacy
from app.conversion.v812_planning import adaptive_shell, measure_features
from app.conversion.v813_coverage import placement_record
from scripts.run_catalogue_milestone_6ap2_baseline import registry_from_diagnostic
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate
from scripts.run_geometry_first_v88 import _canonical
from scripts.run_geometry_first_v812 import GRID_LIMIT, SAMPLING_LIMIT
from scripts.run_geometry_first_v815 import SameScaleDemand
from scripts.v818_benchmark import grid_bounds, locked_pack

CONSTRUCTION_CAP = 10_000
QUALIFICATION_CAP = 2_500


def residual_values(frame: Any, other: Any) -> np.ndarray:
    """Positive means this first-hit surface lies closer to the camera."""
    values = np.zeros(frame.depth.shape, dtype=float)
    values[frame.visible & ~other.visible] = MISSING_RAY_COST_MM
    both = frame.visible & other.visible
    values[both] = np.maximum(frame.depth[both] - other.depth[both], 0)
    return values


def select_regions(scores: np.ndarray) -> list[dict[str, Any]]:
    candidates = np.argwhere(scores > 0).tolist()
    candidates.sort(key=lambda row: (-scores[tuple(row)], row[3], *row[:3]))
    selected = []
    for x, y, z, kind in candidates:
        seed = np.asarray((x, y, z))
        if any(np.all(np.abs(seed - np.asarray(row["seed"])) < (9, 9, 13)) for row in selected):
            continue
        selected.append(
            {"seed": [x, y, z], "missing": kind == 0, "priorityMm": scores[x, y, z, kind]}
        )
        if len(selected) == 3:
            break
    if len(selected) != 3:
        raise ValueError(f"only {len(selected)} separated residual regions")
    return selected


def freeze_evidence(source: Any, parts: tuple, shape: tuple, folder: Path) -> dict[str, Any]:
    """Select residual regions and save the fixed source frames and baseline metrics."""
    unit = np.asarray((8.0, 8.0, 3.2))
    offset = np.asarray((0.0, 0.0, FOUNDATION_HEIGHT * 3.2))
    source_mesh = source.vertices_mm[source.faces] + offset
    assembly_mesh = np.concatenate([special.placement_triangles(p) for p in parts])
    bounds = np.asarray(((0, 0, 0), np.asarray(shape) * unit)) + offset
    scores = np.zeros((*shape, 2), dtype=float)
    for axes in ORTHOGRAPHIC_VIEWS.values():
        camera = camera_for(bounds, axes, 400)
        original = rasterize(source_mesh, camera)
        assembled = rasterize(assembly_mesh, camera)
        for kind, frame, other, mesh in (
            (0, original, assembled, source_mesh),
            (1, assembled, original, assembly_mesh),
        ):
            values = residual_values(frame, other)
            selected = values[frame.visible] > 0
            if not selected.any():
                continue
            faces = frame.face[frame.visible][selected]
            points = np.einsum("ij,ijk->ik", frame.weights[selected], mesh[faces])
            cells = np.floor((points - offset) / unit).astype(int)
            inside = ((cells >= 0) & (cells < shape)).all(axis=1)
            cells = cells[inside]
            np.maximum.at(
                scores[..., kind], tuple(cells.T), values[frame.visible][selected][inside]
            )
    np.savez_compressed(folder / "region-candidates.npz", scores=scores)
    selected = select_regions(scores)
    regions = []
    for row in selected:
        seed = np.asarray(row["seed"])
        low = np.maximum(seed + (-1, -1, -3), 0)
        high = np.minimum(seed + (5, 5, 4), shape)
        row["boundsMm"] = np.stack((low * unit + offset, high * unit + offset)).tolist()
        regions.append(("region-" + str(len(regions)), np.asarray(row["boundsMm"]), 160))
    regions.append(("whole", bounds, 400))
    arrays: dict[str, np.ndarray] = {}
    groups = []
    cameras = []
    for name, frame_bounds, pixels in regions:
        group = {}
        for view, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(frame_bounds, axes, pixels)
            frame = rasterize(source_mesh, camera)
            key = name + "-" + view
            arrays[key + "-depth"] = frame.depth
            arrays[key + "-face"] = frame.face
            arrays[key + "-weights"] = frame.weights
            arrays[key + "-visible"] = frame.visible
            group[key] = View(camera, frame, frame)
            cameras.append(
                {
                    "key": key,
                    "boundsMm": frame_bounds.tolist(),
                    "center": camera.center.tolist(),
                    "basis": camera.basis.tolist(),
                    "pixelsPerMm": camera.pixels_per_mm,
                    "size": camera.size,
                    "distance": camera.distance,
                    "depthSha256": hashlib.sha256(frame.depth.tobytes()).hexdigest(),
                }
            )
        groups.append(group)
    archive = folder / "source-frames.npz"
    np.savez_compressed(archive, **arrays)
    evidence = {
        "regions": selected,
        "cameras": cameras,
        "framesSha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "metrics": evaluate(parts, tuple(groups)),
    }
    (folder / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return evidence


def inherited_registry(parts: tuple, subject_count: int, cavity: np.ndarray) -> frozenset:
    """Derive only exact original subject-stud memberships and verify their bounds."""
    rows = []
    for owner, part in enumerate(parts[:subject_count]):
        shape = geometry(part)
        for stud_index, (connector, box) in enumerate(shape.studs):
            low = np.floor(box.min(0) / (8, 8, 3.2) * 4).astype(int)
            high = np.ceil(box.max(0) / (8, 8, 3.2) * 4).astype(int)
            for cell in product(*(range(int(a), int(b)) for a, b in zip(low, high, strict=True))):
                coarse = (cell[0] // 4, cell[1] // 4, cell[2] // 4 - FOUNDATION_HEIGHT)
                if (
                    all(0 <= c < n for c, n in zip(coarse, cavity.shape, strict=True))
                    and cavity[coarse]
                ):
                    rows.append(
                        {
                            "validatorMember": True,
                            "owner": owner,
                            "partId": part.brick_type.part_id,
                            "position": [part.position.x, part.position.y, part.position.z],
                            "rotation": part.orientation_degrees,
                            "colour": part.color,
                            "studIndex": stud_index,
                            "studCoordinate": connector.coordinate,
                            "microcell": cell,
                        }
                    )
    registry, _ = registry_from_diagnostic(rows, parts, subject_count, cavity)
    return registry


def prepare_model(model: dict[str, str], folder: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"model": model["id"], "status": "blocked", "stage": "source"}
    try:
        raw = Path(model["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != model["sha256"]:
            raise ValueError("source SHA-256 mismatch")
        result["sourceSha256"] = model["sha256"]
        source = prepare_source(
            raw, up_axis=Axis.Y, width_studs=32, max_grid_cells=GRID_LIMIT, source_color=True
        )
        result["source"] = source.metadata
        np.savez_compressed(
            folder / "source-geometry.npz", vertices=source.vertices_mm, faces=source.faces
        )
        result["stage"] = "volume and adaptive shell"
        volume = classify_volume(source, SAMPLING_LIMIT)
        features = measure_features(source, volume)
        adaptive, permission, _ = adaptive_shell(volume, features)
        historical = plan_shell(volume, DEFAULT_SHELL_MM)
        demand = SameScaleDemand(
            source, volume, features, adaptive, historical, permission, grid_bounds(permission), {}
        )
        result["stage"] = "conventional construction"
        index, foundation, packing = locked_pack(demand, CONSTRUCTION_CAP)
        subject = tuple(index.placements.values())
        parts = tuple(lift(part, FOUNDATION_HEIGHT) for part in subject) + foundation.placements
        result.update(
            partCount=len(parts),
            foundationParts=len(foundation.placements),
            packing=packing,
            inventory=dict(Counter(p.brick_type.part_id for p in parts)),
        )
        pose = _canonical(tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in parts), True)
        pose_path = folder / "canonical-poses.json"
        pose_path.write_text(json.dumps(pose, indent=2) + "\n", encoding="utf-8")
        result["poseSha256"] = hashlib.sha256(pose_path.read_bytes()).hexdigest()
        (folder / "stock.json").write_text(
            json.dumps(
                {
                    "subject": [{**placement_record(p), "colorId": p.color_id} for p in subject],
                    "foundation": [
                        {**placement_record(p), "colorId": p.color_id}
                        for p in foundation.placements
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        np.savez_compressed(
            folder / "masks.npz",
            permission=permission,
            cavity=adaptive.hollow,
            foundation=foundation.permission,
            target=volume.target,
            shell=adaptive.shell,
            reinforcement=adaptive.reinforcement,
        )
        result["maskSha256"] = hashlib.sha256((folder / "masks.npz").read_bytes()).hexdigest()
        result["stage"] = "qualification part cap"
        if len(parts) > QUALIFICATION_CAP:
            raise ValueError(f"{len(parts)} parts exceeds qualification cap {QUALIFICATION_CAP}")
        result["stage"] = "source-specific protection"
        registry = inherited_registry(parts, len(subject), adaptive.hollow)
        protection = HistoricalProtection.create(adaptive.hollow, parts, registry)
        (folder / "exceptions.json").write_text(
            json.dumps(sorted(registry), indent=2) + "\n", encoding="utf-8"
        )
        allowed = np.zeros(
            (
                foundation.permission.shape[0],
                foundation.permission.shape[1],
                permission.shape[2] + FOUNDATION_HEIGHT,
            ),
            dtype=bool,
        )
        allowed[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:] = permission
        allowed[:, :, :FOUNDATION_HEIGHT] = foundation.permission
        result["exceptions"] = len(registry)
        result["stage"] = "assembly build"
        state = Assembly.build(
            parts, allowed, frozenset(), QUALIFICATION_CAP, Work(), historical=protection
        )
        result["stage"] = "independent audit"
        state.audit(QUALIFICATION_CAP, Work())
        result["audit"] = "passed"
        result["components"] = len(state.groups)
        if len(state.groups) != 1:
            raise ValueError("assembly has multiple connected components")
        result["stage"] = "regions and frames"
        evidence = freeze_evidence(source, parts, permission.shape, folder)
        result["regions"] = evidence["regions"]
        result["status"] = "eligible"
        result["stage"] = "complete"
    except Exception as error:
        result["reason"] = f"{type(error).__name__}: {error}"
    (folder / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    models = manifest["sources"]
    if len({m["id"] for m in models}) != len(models) or len({m["sha256"] for m in models}) != len(
        models
    ):
        raise ValueError("duplicate source identity")
    if any(not m["id"].isalnum() for m in models):
        raise ValueError("model IDs must be alphanumeric")
    args.output.mkdir(parents=True, exist_ok=False)
    for model in models:
        folder = args.output / model["id"]
        folder.mkdir()
        print(json.dumps(prepare_model(model, folder)), flush=True)


if __name__ == "__main__":
    main()
