"""Offline frozen-baseline qualification under scoped historical cavity protection."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np
from PIL import Image

from app.conversion import specialised_reconstruction
from app.conversion.core import Axis, BrickPlacement, GridPosition
from app.conversion.experimental_assembly import (
    MAX_CAVITY_MICROCELLS,
    MAX_CAVITY_STORAGE_CELLS,
    MAX_INHERITED_STUD_MEMBERSHIPS,
    Assembly,
    Budgets,
    HistoricalProtection,
    Work,
    geometry,
)
from app.conversion.geometry_first_v8 import prepare_source
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, apply_colour
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v88_pose import adapt_legacy
from scripts.run_geometry_first_v88 import _canonical

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {
    "duck": (1975, 20422, 255, 361, 11552, 1904, 13456),
    "mansion": (1330, 1739, 27, 67, 2144, 336, 2480),
}


def verified_hash(path: Path, expected: str) -> str:
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"hash mismatch: {path.name}: {actual} != {expected}")
    return actual


def decode(row: dict) -> BrickPlacement:
    part = BrickPlacement(
        eligible_parts(expanded=True)[row["partId"]],
        GridPosition(*row["position"]),
        row["rotation"],
    )
    return apply_colour(part, REFINEMENT_COLORS_BY_KEY[row["colour"]]) if row["colorId"] else part


def exact_stud_bounds(part: BrickPlacement, stud: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    brick = part.brick_type
    if brick.shape != "rectangular" or brick.family not in ("brick", "plate"):
        raise ValueError("exact reference requires rectangular stock")
    if not 0 <= stud < brick.length_studs * brick.width_studs:
        raise ValueError("unknown stud index")
    x, y = divmod(stud, brick.width_studs)
    x, y = 2 * x + 1, 2 * y + 1
    if part.orientation_degrees == 90:
        x, y = y, 2 * brick.length_studs - x
    elif part.orientation_degrees == 180:
        x, y = 2 * brick.length_studs - x, 2 * brick.width_studs - y
    elif part.orientation_degrees == 270:
        x, y = 2 * brick.width_studs - y, x
    elif part.orientation_degrees != 0:
        raise ValueError("invalid rotation")
    cx = (2 * part.position.x + x) * 40
    cy = (2 * part.position.y + y) * 40
    cz = (part.position.z + brick.height_plates) * 32
    return (cx - 24, cy - 24, cz), (cx + 24, cy + 24, cz + 16)


def registry_from_diagnostic(
    records: list[dict], parts: tuple[BrickPlacement, ...], subject_count: int, cavity: np.ndarray
) -> tuple[frozenset, dict]:
    """Map diagnostic ordinals to exact ordered placements and verify every record."""
    registry = set()
    shape_cache = {}
    classifications = Counter()
    for row in records:
        if not row["validatorMember"]:
            continue
        owner = row["owner"]
        if not isinstance(owner, int) or not 0 <= owner < len(parts):
            raise ValueError(f"unmatched diagnostic owner {owner}")
        part = parts[owner]
        position = [part.position.x, part.position.y, part.position.z]
        if (row["partId"], row["position"], row["rotation"], row["colour"]) != (
            part.brick_type.part_id,
            position,
            part.orientation_degrees,
            part.color,
        ):
            raise ValueError(f"diagnostic owner mapping mismatch: {owner}")
        if owner >= subject_count:
            raise ValueError(f"foundation stud membership: {owner}")
        if owner not in shape_cache:
            shape_cache[owner] = geometry(part)
        shape = shape_cache[owner]
        stud = row["studIndex"]
        if not isinstance(stud, int) or not 0 <= stud < len(shape.studs):
            raise ValueError(f"unmatched stud: {owner}/{stud}")
        connector, box = shape.studs[stud]
        if tuple(row["studCoordinate"]) != connector.coordinate:
            raise ValueError(f"stud identity mismatch: {owner}/{stud}")
        cell = tuple(row["microcell"])
        if len(cell) != 3 or any(type(v) is not int for v in cell):
            raise ValueError(f"invalid microcell: {owner}/{stud}")
        coarse = (cell[0] // 4, cell[1] // 4, cell[2] // 4 - FOUNDATION_HEIGHT)
        if (
            not all(0 <= c < n for c, n in zip(coarse, cavity.shape, strict=True))
            or not cavity[coarse]
        ):
            raise ValueError(f"cell outside cavity: {owner}/{stud}/{cell}")
        low = np.floor(box.min(0) / (8, 8, 3.2) * 4).astype(int)
        high = np.ceil(box.max(0) / (8, 8, 3.2) * 4).astype(int)
        if not all(a <= c < b for a, c, b in zip(low, cell, high, strict=True)):
            raise ValueError(f"cell outside validator membership: {owner}/{stud}/{cell}")
        lo, hi = exact_stud_bounds(part, stud)
        overlap = [
            min(b, (c + 1) * u) - max(a, c * u)
            for a, b, c, u in zip(lo, hi, cell, (20, 20, 8), strict=True)
        ]
        if any(d < 0 for d in overlap):
            raise ValueError(f"exact separation: {owner}/{stud}/{cell}")
        classifications["positive" if all(d > 0 for d in overlap) else "boundary"] += 1
        key = (owner, stud, cell)
        if key in registry:
            raise ValueError(f"duplicate membership: {key}")
        registry.add(key)
    return frozenset(registry), dict(classifications)


def audit_model(name: str, freeze: dict, diagnostics: dict) -> dict:
    started = monotonic()
    result: dict = {"model": name, "qualified": False, "stage": "input verification"}
    try:
        pin = freeze["pins"][name]
        folder = ROOT / "artifacts/v8/multi-source-v818" / name
        mask_path = folder / "frozen-masks.npz"
        pose_path = ROOT / pin["historicalPoses"]
        source_path = ROOT / "artifacts/m7b-corpus" / f"model ({name}).glb"
        result["hashes"] = {
            "source": verified_hash(source_path, pin["sourceSha256"]),
            "poses": verified_hash(pose_path, pin["posesSha256"]),
            "mask": verified_hash(mask_path, freeze["framesAndMasks"][name]["maskSha256"]),
            "protocol": verified_hash(
                ROOT / freeze["historicalProtocol"]["path"], freeze["historicalProtocol"]["sha256"]
            ),
        }
        stock = json.loads((folder / "frozen-stock.json").read_text())
        subject = tuple(decode(row) for row in stock["subject"])
        foundation = tuple(decode(row) for row in stock["foundation"])
        parts = tuple(lift(p, FOUNDATION_HEIGHT) for p in subject) + foundation
        result["parts"] = len(parts)
        pose = json.loads(pose_path.read_text())
        canonical = _canonical(
            tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in parts), True
        )
        if json.loads(json.dumps(canonical["placements"])) != pose["placements"]:
            raise ValueError("ordered canonical placement mismatch")
        if len(parts) != EXPECTED[name][0] or len(foundation) != pose["foundationParts"]:
            raise ValueError("part or foundation count mismatch")
        result["ordered_placements_match"] = True
        with np.load(mask_path, allow_pickle=False) as archive:
            cavity, permission, base_mask = (
                archive["cavity"],
                archive["permission"],
                archive["foundation"],
            )
            allowed = np.zeros(
                (base_mask.shape[0], base_mask.shape[1], permission.shape[2] + FOUNDATION_HEIGHT),
                dtype=bool,
            )
            allowed[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:] = permission
            allowed[:, :, :FOUNDATION_HEIGHT] = base_mask
            if int(cavity.sum()) != EXPECTED[name][1]:
                raise ValueError("cavity count mismatch")
            result["stage"] = "registry verification"
            registry, classification = registry_from_diagnostic(
                diagnostics[name]["records"], parts, len(subject), cavity
            )
            owners = len({e[0] for e in registry})
            studs = len({(e[0], e[1]) for e in registry})
            measured = (
                owners,
                studs,
                classification.get("positive", 0),
                classification.get("boundary", 0),
                len(registry),
            )
            if measured != EXPECTED[name][2:]:
                raise ValueError(f"registry inventory mismatch: {measured}")
            protection = HistoricalProtection.create(cavity, parts, registry)
            result["registry"] = {
                "owners": owners,
                "studs": studs,
                "memberships": len(registry),
                **classification,
                "foundation_memberships": 0,
                "mask_sha256": protection.mask_sha256,
                "cavity_cells": int(cavity.sum()),
                "logical_microcells": int(cavity.sum()) * 64,
            }
            result["limits"] = {
                "storage_cells": MAX_CAVITY_STORAGE_CELLS,
                "logical_microcells": MAX_CAVITY_MICROCELLS,
                "exception_records": MAX_INHERITED_STUD_MEMBERSHIPS,
                "protection_queries": Budgets().protection_queries,
                "validation_work": Budgets().validation_work,
            }
            result["stage"] = "historical foundation validation"
            index = AssemblyIndex.build(subject, permission, expanded=True)
            combined, _, checks = validate_foundation(
                index, Foundation(foundation, base_mask, {}, 0), 2500
            )
            if combined != parts:
                raise ValueError("foundation physical order mismatch")
            result["foundation"] = checks
        result["stage"] = "Assembly.build"
        build_work = Work()
        try:
            state = Assembly.build(
                parts, allowed, frozenset(), 2500, build_work, historical=protection
            )
        finally:
            result["build_work"] = dict(build_work.counts)
        result["build"] = "passed"
        result["components"] = len(state.groups)
        result["stage"] = "independent audit"
        audit_work = Work()
        try:
            state.audit(2500, audit_work)
        finally:
            result["audit_work"] = dict(audit_work.counts)
        result["audit"] = "passed"
        result["qualified"] = True
        result["stage"] = "complete"
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {error}"
    result["seconds"] = monotonic() - started
    return result


def freeze_frames(name: str, freeze: dict, output: Path) -> dict:
    """Freeze source frames and nominal-assembly overlays in the physical frame."""
    source_path = ROOT / "artifacts/m7b-corpus" / f"model ({name}).glb"
    verified_hash(source_path, freeze["pins"][name]["sourceSha256"])
    source = prepare_source(source_path.read_bytes(), up_axis=Axis.Y, width_studs=32)
    expected = freeze["framesAndMasks"][name]
    if (
        source.metadata["upAxis"] != "y"
        or not np.allclose(
            source.metadata["verticesMmExtents"],
            expected["alignment"]["verticesMmExtents"],
            rtol=0,
            atol=1e-9,
        )
        or not np.isclose(
            source.metadata["mmPerSourceUnit"],
            expected["alignment"]["mmPerSourceUnit"],
            rtol=0,
            atol=1e-9,
        )
    ):
        raise ValueError("source alignment mismatch")
    folder = ROOT / "artifacts/v8/multi-source-v818" / name
    stock = json.loads((folder / "frozen-stock.json").read_text())
    parts = tuple(lift(decode(row), FOUNDATION_HEIGHT) for row in stock["subject"]) + tuple(
        decode(row) for row in stock["foundation"]
    )
    canonical = _canonical(tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in parts), True)
    pose = json.loads((ROOT / freeze["pins"][name]["historicalPoses"]).read_text())
    if json.loads(json.dumps(canonical["placements"])) != pose["placements"]:
        raise ValueError("frame placement mismatch")
    offset = np.asarray((0.0, 0.0, FOUNDATION_HEIGHT * 3.2))
    source_triangles = source.vertices_mm[source.faces] + offset
    assembly_triangles = np.concatenate(
        [specialised_reconstruction.placement_triangles(p) for p in parts]
    )
    shape = np.asarray(expected["grid"])
    unit = np.asarray((8.0, 8.0, 3.2))
    regions = []
    for item in freeze["regions"][name]:
        seed = np.asarray(item["seed"])
        low = np.maximum(seed + (-1, -1, -3), 0)
        high = np.minimum(seed + (5, 5, 4), shape)
        regions.append(
            (
                "region-" + str(len(regions)),
                np.stack((low * unit + offset, high * unit + offset)),
                160,
                item["seed"],
            )
        )
    regions.append(("whole", np.asarray(expected["headOrFullRoiMm"]) + offset, 400, None))
    output.mkdir()
    arrays = {}
    cameras = []
    for region, bounds, pixels, seed in regions:
        for view, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, pixels)
            original = rasterize(source_triangles, camera)
            assembled = rasterize(assembly_triangles, camera)
            key = region + "-" + view
            arrays[key + "-depth"] = original.depth
            arrays[key + "-face"] = original.face
            arrays[key + "-weights"] = original.weights
            record = {
                "key": key,
                "seedSubject": seed,
                "seedPhysical": None
                if seed is None
                else [seed[0], seed[1], seed[2] + FOUNDATION_HEIGHT],
                "boundsMm": bounds.tolist(),
                "center": camera.center.tolist(),
                "basis": camera.basis.tolist(),
                "pixelsPerMm": camera.pixels_per_mm,
                "size": camera.size,
                "distance": camera.distance,
                "clipMm": None,
            }
            record["cameraSha256"] = hashlib.sha256(
                json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            record["sourceDepthSha256"] = hashlib.sha256(original.depth.tobytes()).hexdigest()
            cameras.append(record)
            if region == "whole":
                # Source-only red, assembly-only blue, shared coverage cyan.
                pixels_rgb = np.full((pixels, pixels, 3), 245, dtype=np.uint8)
                pixels_rgb[original.visible] = (220, 80, 80)
                pixels_rgb[assembled.visible] = (70, 100, 220)
                pixels_rgb[original.visible & assembled.visible] = (40, 190, 190)
                Image.fromarray(pixels_rgb).save(output / f"alignment-{view}.png")
    archive = output / "source-frames.npz"
    np.savez_compressed(archive, **arrays)
    manifest = {
        "model": name,
        "sourceSha256": freeze["pins"][name]["sourceSha256"],
        "poseSha256": freeze["pins"][name]["posesSha256"],
        "maskSha256": freeze["framesAndMasks"][name]["maskSha256"],
        "sourceUpAxis": "y",
        "sourceToPhysicalTranslationMm": offset.tolist(),
        "physicalWidthMm": 256,
        "sourceScaleMmPerUnit": source.metadata["mmPerSourceUnit"],
        "candidateColour": freeze["candidateColour"],
        "arms": freeze["arms"],
        "budgets": freeze["budgets"],
        "candidateLimits": freeze["candidateLimits"],
        "partCap": freeze["cap"],
        "overlay": "nominal assembly silhouette: source-only red, assembly-only blue, shared cyan",
        "sourceFramesSha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "cameras": cameras,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return {
        "manifest": str(output / "manifest.json"),
        "source_frames_sha256": manifest["sourceFramesSha256"],
        "cameras": len(cameras),
        "alignment": "source transform and scale verified; silhouette overlays generated",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ap2/fine-intersections.json").read_text()
    )
    results = {}
    for name in EXPECTED:
        results[name] = audit_model(name, freeze, diagnostics)
        if results[name]["qualified"]:
            try:
                results[name]["frames"] = freeze_frames(
                    name, freeze, args.output / f"{name}-frames"
                )
            except Exception as error:
                results[name]["frames_error"] = f"{type(error).__name__}: {error}"
        (args.output / f"{name}.json").write_text(json.dumps(results[name], indent=2) + "\n")
        print(json.dumps(results[name], indent=2), flush=True)
    (args.output / "results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
