"""Freeze and run the four M12B.3 comparisons on retained Duck and Mansion inputs."""

import argparse
import json
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import monotonic

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Budgets, Work
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import rasterize
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v83_refinement import MIN_CHANGED_RAYS, MIN_GEOMETRY_RAY_GAIN_MM, _loss
from app.conversion.v84_reconstruction import RAY_DEPTH_NOISE_MM, _rectangular_shapes
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts.run_catalogue_12b2 import (
    OUTPUT as SYNTHETIC,
)
from scripts.run_catalogue_12b2 import candidate_outcomes, compare, decode, json_bytes, save
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_baseline import verified_hash
from scripts.run_catalogue_milestone_6ap2_pilot import BASE, ROOT, evaluate, inputs

OUTPUT = SYNTHETIC.parent / "m12b3"
PILOT = ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json"
DIAGNOSTICS = BASE / "fine-intersections.json"
MODELS = ("duck", "mansion")
ARMS = ("B1", "B2")
ERROR_DISPLAY_MM = 20  # M9B depth-map saturation


def read(path: Path):
    return json.loads(path.read_bytes())


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def protocol() -> dict:
    synthetic = read(SYNTHETIC / "protocol.json")
    verified_hash(
        SYNTHETIC / "protocol.json",
        "a122cf0b7bb3d021e508a7a0dd82e2f1a56ddaf39026ba4d10836dfe5410c4a5",
    )
    verified_hash(PILOT, "0e54eb76f77bf37bb36ed635fcb9b7291307f8b65e1ac03d4f94bb8c04f76256")
    pilot = read(PILOT)
    candidates = {arm: synthetic["orderedCandidates"][arm] for arm in ARMS}
    stocks = {arm: synthetic["orderedStocks"][arm] for arm in ARMS}
    conventional = [p.part_id for p in structural_parts()]
    for arm, ids in candidates.items():
        if (
            [key for key in special.CANDIDATE_IDS if key in ids] != ids
            or conventional + ids != stocks[arm]
            or any(not verified(PART_BY_ID[key], REFINEMENT_COLORS_BY_KEY["black"]) for key in ids)
        ):
            raise ValueError(f"Frozen order, conventional stock or colour changed: {arm}")
    shapes = [[p.part_id, angle] for p, angle, *_ in _rectangular_shapes()]
    if shapes != synthetic["orderedRetilingShapes"]:
        raise ValueError("Frozen oriented retiling order changed")
    scoring = synthetic["scoring"]
    if (scoring["minimumChangedRays"], scoring["minimumMeanGainMm"], scoring["noiseMm"]) != (
        MIN_CHANGED_RAYS,
        MIN_GEOMETRY_RAY_GAIN_MM,
        RAY_DEPTH_NOISE_MM,
    ):
        raise ValueError("Frozen scoring changed")
    models = {}
    for model in MODELS:
        stock = ROOT / "artifacts/v8/multi-source-v818" / model
        frames = BASE / f"baseline-run-02/{model}-frames"
        paths = [
            ROOT / f"artifacts/m7b-corpus/model ({model}).glb",
            ROOT / pilot["pins"][model]["historicalPoses"],
            ROOT / pilot["historicalProtocol"]["path"],
            stock / "frozen-stock.json",
            stock / "frozen-masks.npz",
            frames / "manifest.json",
            frames / "source-frames.npz",
            BASE / "baseline-run-02/results.json",
            PILOT,
            DIAGNOSTICS,
        ]
        try:
            manifest = read(frames / "manifest.json")
            models[model] = {
                "files": {path.relative_to(ROOT).as_posix(): digest(path) for path in paths},
                "regions": [
                    [[x, y, z + FOUNDATION_HEIGHT], row["missing"]]
                    for row in pilot["regions"][model]
                    for x, y, z in [row["seed"]]
                ],
                "cameras": manifest["cameras"],
                "retainedPartCount": pilot["pins"][model]["actualHistoricalParts"],
            }
        except OSError as error:
            models[model] = {"blocked": str(error)}
    return {
        "orderedCandidates": candidates,
        "orderedStocks": stocks,
        "orderedRetilingShapes": shapes,
        "search": "M12B.2 direct enumeration; no optional screening, scheduling or support mode",
        "scoring": scoring,
        "partCap": pilot["cap"],
        "colourPolicy": pilot["candidateColour"],
        "budgets": asdict(Budgets()),
        "candidateLimits": {**synthetic["candidateLimits"], "regions": 3},
        "regionPolicy": "All three archived M6A.P2 regions in frozen order, with physical lift",
        "views": "20 saved source frames per model; 15 regional for search; all 20 for evaluation",
        "protection": "Original owner/stud/microcell exceptions retire on owner removal",
        "coverage": "Frozen target mask, lifted by two plates. Positive body microcells, no studs "
        "or foundation in target or assembly totals. Denominator is 64 microcells per target cell.",
        "utilityThresholds": synthetic["utilityThresholds"],
        "utilityRule": "M12B.2 non-flat gate; no new selection means no expanded-stock benefit",
        "syntheticProtocolSha256": digest(SYNTHETIC / "protocol.json"),
        "runnerSha256": digest(Path(__file__)),
        "executionFiles": {
            path.relative_to(ROOT).as_posix(): digest(path)
            for name in (
                "iterative_reconstruction",
                "specialised_reconstruction",
                "experimental_assembly",
                "specialised_qualification",
                "v84_reconstruction",
            )
            for path in [ROOT / f"backend/app/conversion/{name}.py"]
        },
        "models": models,
    }


def preflight(model: str, spec: dict):
    if "blocked" in spec:
        raise ValueError(spec["blocked"])
    for name, sha in spec["files"].items():
        verified_hash(ROOT / name, sha)
    return inputs(model, read(PILOT), read(DIAGNOSTICS))


def material_counts(model: str, state) -> dict:
    with np.load(ROOT / f"artifacts/v8/multi-source-v818/{model}/frozen-masks.npz") as archive:
        target = archive["target"]
    occupied = set().union(
        *(
            shape.positive_volume
            for owner, shape in state.shapes.items()
            if state.placements[owner].position.z >= FOUNDATION_HEIGHT
        )
    )
    cells = np.array(list(occupied), dtype=np.int32) // 4
    cells[:, 2] -= FOUNDATION_HEIGHT
    covered = int(np.count_nonzero(target[tuple(cells.T)]))
    total = int(target.sum()) * 64
    return {
        "target": total,
        "covered": covered,
        "missing": total - covered,
        "excess": len(occupied) - covered,
        "coverage": covered / total,
    }


def run_pair(output: Path, frozen: dict, model: str) -> None:
    spec = frozen["models"][model]
    (output / model).mkdir(exist_ok=True)
    try:
        baseline, parts, allowed, protection, groups = preflight(model, spec)
    except (OSError, ValueError) as error:
        save(output / model / "preflight.json", {"status": "blocked", "error": str(error)})
        print(f"{model}: preflight blocked: {error}", flush=True)
        return
    save(output / model / "preflight.json", baseline)
    budgets = Budgets(**frozen["budgets"])
    cap = frozen["partCap"]
    regions = tuple((tuple(seed), missing) for seed, missing in spec["regions"])
    for arm in ARMS:
        path = output / model / f"{arm}.json"
        with path.with_suffix(".attempt").open("x") as claim:
            claim.write("One comparative invocation reserved.\n")
        print(f"{model} {arm}: started", flush=True)
        started = monotonic()
        result = engine.reconstruct(
            parts,
            allowed,
            regions,
            groups[:3],
            cap,
            admission=special.Admission(frozenset(frozen["orderedCandidates"][arm])),
            historical=protection,
            budgets=budgets,
            candidate_limits=special.Limits(**frozen["candidateLimits"]),
        )
        record = {
            "model": model,
            "arm": arm,
            "initialInputHashes": baseline["hashes"],
            "searchSeconds": monotonic() - started,
            "result": result.record(),
            "partCount": len(result.placements),
            "identityUsage": dict(Counter(p.brick_type.part_id for p in result.placements)),
            "newIdentities": candidate_outcomes(result),
            "audit": {"status": "unavailable"},
        }
        state = result.state
        if state is not None:
            audit_started = monotonic()
            work = Work(budgets)
            state.audit(cap, work)
            retained = {
                owner
                for owner, part in state.placements.items()
                if owner < len(parts) and part == parts[owner]
            }
            exceptions = frozenset(entry for entry in protection.exceptions if entry[0] in retained)
            foundation = {i for i, part in enumerate(parts) if part.position.z < FOUNDATION_HEIGHT}
            if (
                state.historical is None
                or state.historical.mask != protection.mask
                or state.historical.baseline != parts
                or state.historical.exceptions != exceptions
                or not foundation <= retained
                or any(
                    p.position.z < FOUNDATION_HEIGHT and i not in foundation
                    for i, p in state.placements.items()
                )
                or len(state.groups) != 1
                or len(state.grounded) != len(result.placements)
                or tuple(state.placements.values()) != result.placements
                or any(
                    p.brick_type.part_id not in frozen["orderedStocks"][arm]
                    or (i not in retained and p.color != "black")
                    for i, p in state.placements.items()
                )
            ):
                raise ValueError(
                    f"Final independent audit disagrees with frozen contract: {model} {arm}"
                )
            record["audit"] = {
                "status": "passed",
                "seconds": monotonic() - audit_started,
                "work": dict(work.counts),
                "grounded": sorted(state.grounded),
                "groups": [sorted(group) for group in state.groups],
                "edges": sorted(state.edges),
                "foundationOwners": sorted(foundation),
                "orderedOwners": list(state.placements),
                "historicalMaskSha256": protection.mask_sha256,
                "retainedExceptions": sorted(exceptions),
                "retiredExceptionCount": len(protection.exceptions) - len(exceptions),
            }
            record["material"] = material_counts(model, state)
        save(path, record)
        print(f"{model} {arm}: {result.stop}; audit {record['audit']['status']}", flush=True)


def visual_comparisons(output: Path, groups, parts_by_arm: dict) -> None:
    meshes = {arm: authentic_mesh(parts) for arm, parts in parts_by_arm.items()}
    output.mkdir(exist_ok=True)
    for group in groups:
        key, view = next((key, view) for key, view in group.items() if key.endswith("-front"))
        frames = {
            "source": view.source,
            **{arm: rasterize(mesh, view.camera) for arm, mesh in meshes.items()},
        }
        low, high = np.percentile(
            np.concatenate([f.depth[f.visible] for f in frames.values()]), [1, 99]
        )
        height, width = view.source.depth.shape
        canvas = Image.new("RGB", (width * len(frames), height * 2 + 36), "white")
        draw = ImageDraw.Draw(canvas)
        for i, (label, frame) in enumerate(frames.items()):
            shade = np.zeros(frame.depth.shape, dtype=np.uint8)
            shade[frame.visible] = np.clip(
                (high - frame.depth[frame.visible]) * 220 / max(high - low, 1e-9) + 25, 25, 245
            ).astype(np.uint8)
            canvas.paste(Image.fromarray(shade), (i * width, 18))
            draw.text((i * width + 2, 2), label, fill="black")
            if label != "source":
                union = view.source.visible | frame.visible
                normalized = np.zeros(frame.depth.shape)
                normalized[union] = np.clip(
                    _loss(view.source.depth[union], frame.depth[union]) / ERROR_DISPLAY_MM, 0, 1
                )
                rgb = np.zeros((*frame.depth.shape, 3), dtype=np.uint8)
                rgb[:, :, 0] = normalized * 255
                rgb[:, :, 1] = (1 - normalized) * 160 * union
                canvas.paste(Image.fromarray(rgb), (i * width, height + 36))
        draw.text((2, height + 20), f"Depth error ({ERROR_DISPLAY_MM} mm saturation)", fill="black")
        canvas.save(output / f"{key}.png")


def evaluate_pair(output: Path, frozen: dict, model: str) -> None:
    if read(output / model / "preflight.json").get("status") == "blocked":
        return
    _, initial, _, _, groups = preflight(model, frozen["models"][model])
    # Normalise via the same ordered pose representation used by the renderer.
    parts_by_arm = {"initial": tuple(decode(engine.pose_record(p)) for p in initial)}
    metrics = {}
    for arm in ARMS:
        path = output / model / f"{arm}.json"
        record = read(path)
        if record["audit"]["status"] != "passed":
            continue
        parts = tuple(map(decode, record["result"]["finalPlacements"]))
        parts_by_arm[arm] = parts
        prior = next((key for key in metrics if parts_by_arm[key] == parts), None)
        metrics[arm] = metrics[prior] if prior else evaluate(parts, groups)
        save(output / model / f"{arm}-fidelity.json", metrics[arm])
        print(f"{model} {arm}: fidelity evaluated", flush=True)
    if all(arm in metrics for arm in ARMS):
        comparison = compare(
            {"fidelity": metrics["B1"]},
            {"fidelity": metrics["B2"]},
            model,
            frozen["utilityThresholds"],
        )
        comparison["committedNewIdentities"] = {
            key: len(row["finalCommittedPlacements"])
            for key, row in read(output / model / "B2.json")["newIdentities"].items()
        }
        comparison["expandedStockUtilityEstablished"] = comparison["passed"] and any(
            comparison["committedNewIdentities"].values()
        )
        save(output / model / "comparison.json", comparison)
        visual_comparisons(output / model / "visuals", groups, parts_by_arm)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("freeze", "run", "evaluate"))
    parser.add_argument("--output", type=Path, default=OUTPUT / "real-models")
    parser.add_argument("--model", choices=MODELS)
    options = parser.parse_args()
    path = options.output / "protocol.json"
    current = protocol()
    if options.command == "freeze":
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(json_bytes(current))
        print(f"Frozen protocol SHA-256: {digest(path)}", flush=True)
        return
    if path.read_bytes() != json_bytes(current):
        raise ValueError("Real-model protocol or inputs changed after freeze")
    for model in (options.model,) if options.model else MODELS:
        operation = run_pair if options.command == "run" else evaluate_pair
        operation(options.output, current, model)


if __name__ == "__main__":
    main()
