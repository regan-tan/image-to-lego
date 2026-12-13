"""Verify and independently audit a sealed conventional pilot without refinement."""

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from app.conversion.core import Axis
from app.conversion.experimental_assembly import Assembly, Budgets, HistoricalProtection, Work
from app.conversion.geometry_first_v8 import prepare_source
from app.conversion.iterative_reconstruction import CandidateExperiment
from app.conversion.specialised_reconstruction import DEFAULT_LIMITS
from app.conversion.v8_visuals import Frame, camera_for
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v88_pose import adapt_legacy
from scripts.prepare_independent_baseline import inherited_registry, select_regions
from scripts.run_catalogue_milestone_6ap2_baseline import decode, verified_hash
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate
from scripts.run_geometry_first_v88 import _canonical


def load_baseline(seal: dict[str, Any], name: str) -> tuple[Any, ...]:
    if (
        seal["budgets"] != asdict(Budgets())
        or seal["candidateLimits"] != asdict(DEFAULT_LIMITS)
        or seal["candidateExperiment"] != asdict(CandidateExperiment())
        or seal["candidateColour"] != "black"
        or seal["partCap"] != 2500
    ):
        raise ValueError("experimental contract differs")
    for path, digest in seal["protocols"].items():
        verified_hash(Path(path), digest)
    if "corpus" in seal:
        corpus = seal["corpus"]
        verified_hash(Path(corpus["path"]), corpus["sha256"])
        sources = json.loads(Path(corpus["path"]).read_text(encoding="utf-8"))["sources"]
        match = [row for row in sources if row["id"] == name]
        if len(match) != 1 or match[0]["sha256"] != seal["models"][name]["sourceSha256"]:
            raise ValueError("corpus identity mismatch")
    snapshot = seal["geometrySnapshot"]
    verified_hash(Path(snapshot["path"]), snapshot["sha256"])
    for entry in json.loads(Path(snapshot["path"]).read_text())["files"]:
        verified_hash(Path(entry["path"]), entry["sha256"])
    verified_hash(Path(seal["offsets"]["path"]), seal["offsets"]["sha256"])
    pin = seal["models"][name]
    source_path, folder = Path(pin["source"]), Path(pin["folder"])
    verified_hash(source_path, pin["sourceSha256"])
    required = {
        "canonical-poses.json",
        "stock.json",
        "masks.npz",
        "exceptions.json",
        "source-geometry.npz",
        "region-candidates.npz",
        "source-frames.npz",
        "evidence.json",
        "result.json",
    }
    if set(pin["files"]) != required:
        raise ValueError("incomplete artifact seal")
    for file, digest in pin["files"].items():
        verified_hash(folder / file, digest)
    result = json.loads((folder / "result.json").read_text())
    evidence = json.loads((folder / "evidence.json").read_text())
    if result["status"] != "eligible" or result["sourceSha256"] != pin["sourceSha256"]:
        raise ValueError("source or eligibility mismatch")
    if result["poseSha256"] != pin["files"]["canonical-poses.json"]:
        raise ValueError("ordered pose hash mismatch")
    source = prepare_source(source_path.read_bytes(), up_axis=Axis.Y, width_studs=32)
    if source.metadata != result["source"]:
        raise ValueError("source scale or metadata mismatch")
    with np.load(folder / "source-geometry.npz", allow_pickle=False) as geom:
        if not (
            np.array_equal(geom["vertices"], source.vertices_mm)
            and np.array_equal(geom["faces"], source.faces)
        ):
            raise ValueError("canonical source geometry mismatch")
    stock = json.loads((folder / "stock.json").read_text())
    subject = tuple(decode(p) for p in stock["subject"])
    foundation = tuple(decode(p) for p in stock["foundation"])
    parts = tuple(lift(p, FOUNDATION_HEIGHT) for p in subject) + foundation
    canonical = _canonical(tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in parts), True)
    if json.loads(json.dumps(canonical)) != json.loads(
        (folder / "canonical-poses.json").read_text()
    ):
        raise ValueError("ordered canonical pose mismatch")
    if (
        len(parts) != result["partCount"]
        or len(foundation) != result["foundationParts"]
        or len(parts) > 2500
    ):
        raise ValueError("part count or cap mismatch")
    if dict(Counter(p.brick_type.part_id for p in parts)) != result["inventory"]:
        raise ValueError("inventory mismatch")
    with np.load(folder / "masks.npz", allow_pickle=False) as masks:
        permission, cavity, base = masks["permission"], masks["cavity"], masks["foundation"]
        subject_index = AssemblyIndex.build(subject, permission, expanded=True)
        validate_foundation(subject_index, Foundation(foundation, base, {}, 0), 2500)
        allowed = np.zeros(
            (base.shape[0], base.shape[1], permission.shape[2] + FOUNDATION_HEIGHT), bool
        )
        allowed[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:] = permission
        allowed[:, :, :FOUNDATION_HEIGHT] = base
        saved = frozenset(
            (row[0], row[1], tuple(row[2]))
            for row in json.loads((folder / "exceptions.json").read_text())
        )
        if saved != inherited_registry(parts, len(subject), cavity):
            raise ValueError("protection membership mismatch")
        protection = HistoricalProtection.create(cavity, parts, saved)
        state = Assembly.build(parts, allowed, frozenset(), 2500, Work(), historical=protection)
        state.audit(2500, Work())
        if len(state.groups) != 1:
            raise ValueError("disconnected assembly")
        with np.load(folder / "region-candidates.npz", allow_pickle=False) as region_data:
            selected = select_regions(region_data["scores"])
        if any(
            {k: row[k] for k in ("seed", "missing", "priorityMm")} != expected
            for row, expected in zip(evidence["regions"], selected, strict=True)
        ):
            raise ValueError("region selection mismatch")
        if result["regions"] != evidence["regions"]:
            raise ValueError("region record mismatch")
        shape = permission.shape
    if (
        hashlib.sha256((folder / "source-frames.npz").read_bytes()).hexdigest()
        != evidence["framesSha256"]
    ):
        raise ValueError("frame archive hash mismatch")
    groups: list[dict[str, View]] = [{}, {}, {}, {}]
    unit = np.asarray((8.0, 8.0, 3.2))
    offset = np.asarray((0.0, 0.0, FOUNDATION_HEIGHT * 3.2))
    with np.load(folder / "source-frames.npz", allow_pickle=False) as archive:
        expected_keys = set()
        for group in range(4):
            if group < 3:
                seed = np.asarray(evidence["regions"][group]["seed"])
                bounds = np.stack(
                    (
                        np.maximum(seed + (-1, -1, -3), 0) * unit + offset,
                        np.minimum(seed + (5, 5, 4), shape) * unit + offset,
                    )
                )
                prefix = f"region-{group}"
                pixels = 160
                if bounds.tolist() != evidence["regions"][group]["boundsMm"]:
                    raise ValueError("region bounds mismatch")
            else:
                bounds = np.asarray(((0, 0, 0), np.asarray(shape) * unit)) + offset
                prefix = "whole"
                pixels = 400
            for view, axes in ORTHOGRAPHIC_VIEWS.items():
                key = f"{prefix}-{view}"
                camera = camera_for(bounds, axes, pixels)
                row = next((x for x in evidence["cameras"] if x["key"] == key), None)
                if (
                    row is None
                    or row["boundsMm"] != bounds.tolist()
                    or row["center"] != camera.center.tolist()
                    or row["basis"] != camera.basis.tolist()
                    or row["pixelsPerMm"] != camera.pixels_per_mm
                    or row["size"] != pixels
                    or row["distance"] != camera.distance
                ):
                    raise ValueError("camera mismatch")
                expected_keys.update(
                    key + "-" + suffix for suffix in ("depth", "face", "weights", "visible")
                )
                depth = archive[key + "-depth"]
                face = archive[key + "-face"]
                weights = archive[key + "-weights"]
                visible = archive[key + "-visible"]
                if (
                    hashlib.sha256(depth.tobytes()).hexdigest() != row["depthSha256"]
                    or not np.array_equal(visible, face >= 0)
                    or depth.shape != (pixels, pixels)
                    or face.shape != (pixels, pixels)
                    or weights.shape != (int(visible.sum()), 3)
                ):
                    raise ValueError("source frame mismatch")
                frame = Frame(depth, face, weights)
                groups[group][key] = View(camera, frame, frame)
        if set(archive.files) != expected_keys or len(evidence["cameras"]) != 20:
            raise ValueError("unexpected source frame inventory")
    metrics = evaluate(parts, tuple(groups))
    if metrics != evidence["metrics"]:
        raise ValueError("baseline metrics mismatch")
    summary = {
        "model": name,
        "sourceSha256": pin["sourceSha256"],
        "poseSha256": result["poseSha256"],
        "partCount": len(parts),
        "foundationParts": len(foundation),
        "exceptions": len(saved),
        "regions": result["regions"],
        "audit": "passed",
        "metricsMatch": True,
        "frames": 20,
        "status": "replayed",
    }
    regions = tuple(
        ((row["seed"][0], row["seed"][1], row["seed"][2] + FOUNDATION_HEIGHT), row["missing"])
        for row in evidence["regions"]
    )
    return summary, state, regions, tuple(groups)


def replay(seal: dict[str, Any], name: str) -> dict[str, Any]:
    return load_baseline(seal, name)[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seal", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    seal = json.loads(args.seal.read_text(encoding="utf-8-sig"))
    args.output.mkdir(parents=True, exist_ok=False)
    for name in seal["models"]:
        try:
            row = replay(seal, name)
        except Exception as error:
            row = {"model": name, "status": "blocked", "reason": f"{type(error).__name__}: {error}"}
        (args.output / f"{name}.json").write_text(
            json.dumps(row, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
