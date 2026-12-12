"""Bounded offline paired-objective diagnostic; never changes the fitter."""

import argparse
import json
import math
from dataclasses import asdict
from itertools import islice
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_qualification as geometry
from app.conversion import specialised_reconstruction as special
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Budgets, Work, WorkLimit
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_refinement import MIN_CHANGED_RAYS, MIN_GEOMETRY_RAY_GAIN_MM, _loss
from app.conversion.v84_reconstruction import RAY_DEPTH_NOISE_MM
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import BASE, ROOT, inputs, peak_working_set_bytes

OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-10c"
DIAGNOSTIC_BUDGET = Budgets(seconds=900, raster_work=20_000_000_000, validation_work=100_000_000)
MAX_GEOMETRY_BUILDS = 6000
MAX_ARRANGEMENTS = 6
MAX_VIEWS = 20


def prepare(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    selection = {}
    for model in ("duck", "mansion"):
        control = json.loads(
            (ROOT / f"artifacts/catalog-expansion/milestone-10b/{model}-p0/result.json").read_text()
        )
        candidates = control["result"]["candidates"]
        eligible = [c for c in candidates if c["version"] == 0 and "meanGainMm" in c]
        rejected = [c for c in eligible if c["failure"] == "existing selection policy"][:2]
        selected = [c for c in eligible if c["failure"] is None][:1]
        others = [c for c in eligible if c["failure"] == "better local arrangement"][:1]
        chosen = [{"source": "p0", "candidate": c} for c in rejected + selected + others]
        if model == "duck":
            treatment = json.loads(
                (ROOT / "artifacts/catalog-expansion/milestone-10b/duck-p1/result.json").read_text()
            )
            for key, angle in (("24307", 0), ("24299", 180)):
                matches = [
                    c
                    for c in treatment["result"]["candidates"]
                    if c["version"] == 0
                    and c["partId"] == key
                    and c["position"] == [15, 11, 21]
                    and c["rotation"] == angle
                    and "meanGainMm" in c
                ]
                if len(matches) != 1:
                    raise ValueError("repair candidate is not uniquely recorded")
                chosen.append({"source": "p1 repair", "candidate": matches[0]})
        if len(chosen) > MAX_ARRANGEMENTS:
            raise ValueError("sample limit")
        selection[model] = chosen
    manifest = {
        "rule": (
            "first two scored policy rejections, first selected and first better-local "
            "trial at version 0; plus both specified Duck P1 repairs"
        ),
        "selection": selection,
        "maxArrangementsPerModel": MAX_ARRANGEMENTS,
        "maxViewsPerArrangement": MAX_VIEWS,
        "maxGeometryBuildsPerModel": MAX_GEOMETRY_BUILDS,
        "budgetsPerModel": asdict(DIAGNOSTIC_BUDGET),
        "rasterLimitIsFragmentCandidates": True,
    }
    (output / "sampling-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def placement(row: dict) -> BrickPlacement:
    return BrickPlacement(
        PART_BY_ID[row["partId"]], GridPosition(*row["position"]), row["rotation"], row["colour"]
    )


def full_frames(mesh: np.ndarray, groups: tuple, work: Work) -> list[list[np.ndarray]]:
    return [
        [engine.measured_raster(mesh, view.camera, work).depth for view in group.values()]
        for group in groups
    ]


def full_scores(before: list, after: list, groups: tuple) -> dict:
    regional = []
    rays = 0
    whole = {}
    for region_id, group in enumerate(groups):
        gain = 0.0
        views = {}
        for index, (name, view) in enumerate(group.items()):
            old, new = before[region_id][index], after[region_id][index]
            changed = ~np.isclose(old, new, rtol=0, atol=RAY_DEPTH_NOISE_MM)
            gain += float(
                (
                    _loss(view.source.depth[changed], old[changed])
                    - _loss(view.source.depth[changed], new[changed])
                ).sum()
            )
            rays += int(changed.sum()) if region_id < 3 else 0
            if region_id == 3:
                a, b, c = view.source.visible, np.isfinite(old), np.isfinite(new)
                views[name] = {
                    "beforeLoss": float(_loss(view.source.depth, old).sum()),
                    "afterLoss": float(_loss(view.source.depth, new).sum()),
                    "beforeMissing": int((a & ~b).sum()),
                    "afterMissing": int((a & ~c).sum()),
                    "beforeExcess": int((b & ~a).sum()),
                    "afterExcess": int((c & ~a).sum()),
                    "beforeIou": float((a & b).sum() / max(1, (a | b).sum())),
                    "afterIou": float((a & c).sum() / max(1, (a | c).sum())),
                    "beforeUnion": int((a | b).sum()),
                    "afterUnion": int((a | c).sum()),
                }
        if region_id < 3:
            regional.append(gain)
        else:
            whole = views
    mean = sum(regional) / max(1, rays)
    return {
        "meanGainMm": mean,
        "changedRays": rays,
        "regionalGainMmRays": regional,
        "policyPass": rays >= MIN_CHANGED_RAYS
        and mean >= MIN_GEOMETRY_RAY_GAIN_MM
        and min(regional) >= -RAY_DEPTH_NOISE_MM
        and sum(regional) >= -RAY_DEPTH_NOISE_MM,
        "wholeViews": whole,
        "wholeBeforeMeanMm": sum(v["beforeLoss"] for v in whole.values())
        / max(1, sum(v["beforeUnion"] for v in whole.values())),
        "wholeAfterMeanMm": sum(v["afterLoss"] for v in whole.values())
        / max(1, sum(v["afterUnion"] for v in whole.values())),
    }


def run_model(output: Path, model: str) -> None:
    manifest = json.loads((output / "sampling-manifest.json").read_text())
    out = output / f"{model}.json"
    if out.exists():
        raise FileExistsError(out)
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    _, parts, allowed, protection, groups = inputs(model, freeze, diagnostics)
    if sum(len(g) for g in groups) != MAX_VIEWS:
        raise ValueError("unexpected frame count")
    work = Work(DIAGNOSTIC_BUDGET)
    started = monotonic()
    cache: dict[BrickPlacement, np.ndarray] = {}
    results: list[dict] = []

    def mesh(items: tuple[BrickPlacement, ...], authored: bool) -> np.ndarray:
        triangles = []
        for p in items:
            work.charge("diagnostic geometry visits")
            if authored:
                if p not in cache:
                    work.charge("authored geometry builds")
                    if work.counts["authored geometry builds"] > MAX_GEOMETRY_BUILDS:
                        raise WorkLimit("diagnostic geometry build limit")
                    cache[p] = authentic_mesh((p,))
                triangles.append(cache[p])
            else:
                triangles.append(special.placement_triangles(p))
        return np.concatenate(triangles)

    def save(stop: str) -> None:
        out.write_text(
            json.dumps(
                {
                    "model": model,
                    "stop": stop,
                    "cases": results,
                    "work": dict(work.counts),
                    "elapsedSeconds": monotonic() - started,
                    "peakWorkingSetBytes": peak_working_set_bytes(),
                },
                indent=2,
            )
            + "\n"
        )

    try:
        state = Assembly.build(
            parts, allowed, frozenset(), freeze["cap"], work, historical=protection
        )
        nominal_before = full_frames(mesh(parts, False), groups, work)
        authored_before = full_frames(mesh(parts, True), groups, work)
        for entry in manifest["selection"][model]:
            row = entry["candidate"]
            case = {"sample": entry, "status": "incomplete"}
            results.append(case)
            p = placement(row)
            removed = state.removed_by(p, work)
            if sorted(removed) != row["removedOwners"]:
                raise ValueError("removed owners do not match saved candidate")
            repacked = engine.repack(state, p, removed, "black")
            if repacked is None:
                raise ValueError("repacking failed")
            low = tuple(
                max(0.0, (v - special.DEFAULT_LIMITS.support_drop) * u)
                for v, u in zip(
                    (p.position.x, p.position.y, p.position.z), geometry.MM_SCALE, strict=True
                )
            )
            high = tuple(s.stop * u for s, u in zip(envelope(p), geometry.MM_SCALE, strict=True))
            nearby = state.spatial.query((low, high), work)
            retained = tuple(state.placements[i] for i in nearby if i not in removed)
            if entry["source"] == "p1 repair":
                options = engine.support_retile(state, p, removed, repacked, set(nearby), work)
            else:
                plans = special.support_plans(
                    p, retained + repacked[1:], special.DEFAULT_LIMITS, mixed_stock=True
                )
                options = (
                    (removed, repacked + tuple(s for s in support))
                    for support in islice(plans, special.DEFAULT_LIMITS.support_plans)
                )
            recovered = None
            for candidate_removed, added in options:
                try:
                    trial = state.propose(candidate_removed, added, freeze["cap"], work)
                except ValueError:
                    continue
                gain, rays, regional = engine.patch_gain(
                    state, candidate_removed, added, groups[:3], work
                )
                if (
                    math.isclose(gain, row["meanGainMm"], rel_tol=0, abs_tol=1e-9)
                    and rays == row["changedRays"]
                ):
                    recovered = candidate_removed, added, trial, gain, rays, regional
                    break
            if recovered is None:
                case["status"] = "not recovered exactly"
                save("incomplete arrangement")
                continue
            candidate_removed, added, trial, gain, rays, regional = recovered
            case.update(
                {
                    "removedOwners": sorted(candidate_removed),
                    "removedPlacements": [
                        engine.pose_record(state.placements[i]) for i in sorted(candidate_removed)
                    ],
                    "addedPlacements": [engine.pose_record(a) for a in added],
                    "retainedOwnerCount": len(state.placements) - len(candidate_removed),
                    "independentAudit": "passed",
                    "nominalOriginal": {
                        "meanGainMm": gain,
                        "changedRays": rays,
                        "regionalGainMmRays": regional,
                    },
                }
            )
            trial_parts = tuple(trial.placements.values())
            nominal_after = full_frames(mesh(trial_parts, False), groups, work)
            authored_after = full_frames(mesh(trial_parts, True), groups, work)
            case["nominalFull"] = full_scores(nominal_before, nominal_after, groups)
            case["authoredFull"] = full_scores(authored_before, authored_after, groups)
            case["status"] = "complete"
            save("running")
        save("complete" if all(c["status"] == "complete" for c in results) else "incomplete")
    except WorkLimit as error:
        save(str(error))
    except KeyboardInterrupt:
        save("interrupted")
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--model", choices=("duck", "mansion"))
    args = parser.parse_args()
    if args.prepare:
        prepare(args.output)
    elif args.model:
        run_model(args.output, args.model)
    else:
        parser.error("use --prepare or --model")


if __name__ == "__main__":
    main()
