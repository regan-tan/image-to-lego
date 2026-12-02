"""Resumable, offline A3 replacement-plan diagnostic; never mutates the baseline."""

import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import asdict, replace
from itertools import islice, product
from pathlib import Path

import numpy as np

from app.conversion import iterative_reconstruction as engine
from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as special
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Budgets, Work, WorkLimit, permissions
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_refinement import MIN_CHANGED_RAYS, MIN_GEOMETRY_RAY_GAIN_MM
from app.conversion.v84_reconstruction import MAX_REMOVED_PARTS, RAY_DEPTH_NOISE_MM, pose_record
from scripts import run_catalogue_milestone_6a3a_a2 as a2
from scripts import run_catalogue_milestone_6ap2_pilot as pilot

# Diagnostic limits, not operational search settings. Work limits apply per invocation.
BATCH_POSES = 16
MAX_BATCH_POSES = 64
MAX_TRIALS = MAX_BATCH_POSES * special.DEFAULT_LIMITS.support_plans
MAX_AUDITS = 12
MAX_REPRESENTATIVE_AUDITS = 4
MAX_AUTHORED = 2
MAX_OUTPUT_BYTES = 32_000_000
BUDGETS = Budgets(seconds=600, validation_work=100_000_000, protection_queries=50_000_000)
EXPECTED_RECORDS = {"duck": 578, "mansion": 172}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def placement(row):
    if (
        row.get("partId") not in special.EXPERIMENTAL_IDS
        or row.get("colour") != "black"
        or type(row.get("rotation")) is not int
        or row["rotation"] not in (0, 90, 180, 270)
        or not isinstance(row.get("position"), list)
        or len(row["position"]) != 3
        or any(type(x) is not int for x in row["position"])
    ):
        raise ValueError("invalid saved pose")
    return BrickPlacement(
        PART_BY_ID[row["partId"]], GridPosition(*row["position"]), row["rotation"], "black"
    )


def schedule(rows):
    """Round-robin region/identity/rotation/height strata; retain all memberships."""
    poses = {}
    memberships = set()
    for row in rows:
        p = placement(row)
        region = row.get("region")
        if type(region) is not int or region not in range(3):
            raise ValueError("invalid saved region")
        key = a2.pose_key(p)
        if (key, region) in memberships:
            raise ValueError("duplicate region-pose record")
        memberships.add((key, region))
        entry = poses.setdefault(key, {**pose_record(p), "regions": []})
        entry["regions"].append(region)
    strata = defaultdict(list)
    for key, row in poses.items():
        row["regions"].sort()
        strata[(row["regions"][0], key[0], key[4], key[3])].append(row)
    for values in strata.values():
        values.sort(key=lambda r: tuple(r["position"]))
    buckets = defaultdict(list)
    keys = sorted(strata, key=lambda k: (k[0], k[1], k[3], k[2]))
    while keys:
        remaining = []
        for key in keys:
            buckets[key[:2]].append(strata[key].pop(0))
            if strata[key]:
                remaining.append(key)
        keys = remaining
    # Round-robin nonempty region/identity groups.
    ordered = []
    keys = sorted(buckets)
    while keys:
        remaining = []
        for key in keys:
            ordered.append(buckets[key].pop(0))
            if buckets[key]:
                remaining.append(key)
        keys = remaining
    return ordered


def identity(name, source, freeze_path, diagnostic_path):
    files = [
        source,
        freeze_path,
        diagnostic_path,
        Path(__file__),
        Path(engine.__file__),
        Path(special.__file__),
        Path(pilot.__file__),
        Path(a2.__file__),
        Path(q.__file__),
        Path(mixed.__file__),
        Path(__import__("app.conversion.experimental_assembly", fromlist=["x"]).__file__),
    ]
    return {
        "model": name,
        "hashes": {str(p.resolve()): digest(p) for p in files},
        "budgets": asdict(BUDGETS),
        "supportPlans": special.DEFAULT_LIMITS.support_plans,
        "maxBatchPoses": MAX_BATCH_POSES,
        "maxTrials": MAX_TRIALS,
        "maxAudits": MAX_AUDITS,
        "maxRepresentativeAudits": MAX_REPRESENTATIVE_AUDITS,
        "maxAuthored": MAX_AUTHORED,
        "outputBytes": MAX_OUTPUT_BYTES,
        "representativeAudit": "first four non-selection-passing eligible plans per batch",
    }


def load_checkpoint(path, config, poses):
    if not path.exists():
        return {"configuration": config, "schedule": poses, "results": {}, "interruptions": []}
    checkpoint = json.loads(path.read_text(encoding="utf-8"))
    if checkpoint.get("configuration") != config or checkpoint.get("schedule") != poses:
        raise ValueError("checkpoint input, configuration, or schedule mismatch")
    return checkpoint


def save(path, checkpoint):
    encoded = json.dumps(checkpoint, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(encoded) > MAX_OUTPUT_BYTES:
        raise WorkLimit("diagnostic output limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(encoded + b"\n")
    temporary.replace(path)


def verify_saved(rows, state, work):
    for row in rows:
        p = placement(row)
        shape = state.cache.get(p, work)
        status = a2.primary_status(p, shape, state.allowed, state.historical, work)
        if status != "passed":
            raise ValueError(f"saved primary pose mismatch: {pose_record(p)}: {status}")
        if sorted(state.removed_by(p, work)) != sorted(row["overlappingOwners"]):
            raise ValueError(f"saved overlap mismatch: {pose_record(p)}")


def protection_detail(added, state, work):
    """Recheck added placements to identify the first rejected role and cavity cells."""
    for index, p in enumerate(added):
        shape = state.cache.get(p, work)
        try:
            permissions(
                p,
                shape,
                state.allowed,
                state.protected,
                work,
                owner=state.next_id + index,
                historical=state.historical,
            )
        except ValueError as error:
            result = {"placement": pose_record(p), "index": index, "reason": str(error)}
            if state.historical and "cavity" in str(error):
                cells = []
                if "body" in str(error):
                    cells = [
                        list(c)
                        for c in sorted(shape.coverage)
                        if state.historical.contains(c, work)
                    ]
                else:
                    for stud_index, (_, box) in enumerate(shape.studs):
                        low = np.floor(box.min(0) / q.MM_SCALE * 4).astype(int)
                        high = np.ceil(box.max(0) / q.MM_SCALE * 4).astype(int)
                        for cell in product(
                            *(range(int(a), int(b)) for a, b in zip(low, high, strict=True))
                        ):
                            if state.historical.contains(cell, work):
                                cells.append({"studIndex": stud_index, "cell": list(cell)})
                result["cavityCells"] = cells
            return result
    return None


def evaluate_pose(state, p, frames, cap, work, index, limits, progress):
    removed = state.removed_by(p, work)
    result = {
        "removedOwners": sorted(removed),
        "retainedOwnerCount": len(state.placements) - len(removed),
        "trials": [],
        "status": "incomplete",
    }
    progress(result)
    if not removed:
        result["failure"] = "no overlapping owners"
    elif len(removed) > MAX_REMOVED_PARTS:
        result["failure"] = "owner removal limit"
    elif any(state.placements[i].position.z == 0 for i in removed):
        result["failure"] = "foundation restriction"
    elif not any(removed <= group for group in state.groups):
        result["failure"] = "disconnected removed owners"
    elif any(
        state.placements[i].brick_type.part_id in mixed.COMPATIBLE_HISTORICAL_IDS
        and not all(
            a.start <= b.start and b.stop <= a.stop
            for a, b in zip(envelope(p), envelope(state.placements[i]), strict=True)
        )
        for i in removed
    ):
        result["failure"] = "partial historical owner removal"
    elif any(state.placements[i].brick_type.part_id in mixed.CURVED_IDS for i in removed):
        result["failure"] = "curved historical owner removal unreviewed"
    else:
        repacked = engine.repack(state, p, removed, "black")
        if repacked is None:
            result["failure"] = "repack limit"
        else:
            low = tuple(
                max(0.0, v - special.DEFAULT_LIMITS.support_drop * unit)
                for v, unit in zip(
                    np.asarray((p.position.x, p.position.y, p.position.z)) * q.MM_SCALE,
                    q.MM_SCALE,
                    strict=True,
                )
            )
            high = tuple(s.stop * unit for s, unit in zip(envelope(p), q.MM_SCALE, strict=True))
            nearby = sorted(set(state.spatial.query((low, high), work)) - removed)
            retained = tuple(state.placements[i] for i in nearby)
            result["receivers"] = [list(c.coordinate) for c in state.cache.get(p, work).receivers]
            result["nearbyStuds"] = [
                {"owner": i, "coordinate": list(stud.coordinate)}
                for i in nearby
                for stud, _ in state.shapes[i].studs
            ]
            result["directSupportingOwners"] = [
                i for i in nearby if mixed.nominal_contact(state.placements[i], p)
            ]
            result["directSupportingRetiling"] = [
                pose_record(stock) for stock in repacked[1:] if mixed.nominal_contact(stock, p)
            ]
            plans = special.support_plans(
                p, retained + repacked[1:], special.DEFAULT_LIMITS, mixed_stock=True
            )
            for support in islice(plans, special.DEFAULT_LIMITS.support_plans):
                if limits["trials"] >= MAX_TRIALS:
                    raise WorkLimit("trial limit")
                limits["trials"] += 1
                added = repacked + tuple(replace(s, color="black") for s in support)
                trial = {
                    "added": [pose_record(s) for s in added],
                    "retilingCount": len(repacked) - 1,
                    "supportCount": len(support),
                    "status": "incomplete",
                }
                result["trials"].append(trial)
                progress(result)
                try:
                    prospective = state.propose(removed, added, cap, work, independent=False)
                except ValueError as error:
                    trial.update(status="rejected", failure=str(error))
                    if "protect" in str(error) or str(error) == "material permission":
                        detail = protection_detail(added, state, work)
                        if detail:
                            detail["role"] = (
                                "primary"
                                if detail["index"] == 0
                                else "retiling"
                                if detail["index"] < len(repacked)
                                else "support"
                            )
                        trial["permissionDetail"] = detail
                    progress(result)
                    continue
                trial["incremental"] = "passed"
                trial["retiredExceptions"] = (
                    sorted(state.historical.exceptions - prospective.historical.exceptions)
                    if state.historical
                    else []
                )
                progress(result)
                gain, rays, regional = engine.patch_gain(state, removed, added, frames, work)
                passed = (
                    rays >= MIN_CHANGED_RAYS
                    and gain >= MIN_GEOMETRY_RAY_GAIN_MM
                    and bool(regional)
                    and min(regional) >= -RAY_DEPTH_NOISE_MM
                )
                trial["score"] = {
                    "gainMm": gain,
                    "changedRays": rays,
                    "regionalGain": regional,
                    "regionalNonRegression": bool(regional)
                    and min(regional) >= -RAY_DEPTH_NOISE_MM,
                    "selectionPass": passed,
                    "failureReasons": [
                        reason
                        for failed, reason in (
                            (rays < MIN_CHANGED_RAYS, "insufficient changed rays"),
                            (gain < MIN_GEOMETRY_RAY_GAIN_MM, "insufficient mean gain"),
                            (
                                not regional or min(regional) < -RAY_DEPTH_NOISE_MM,
                                "regional regression",
                            ),
                        )
                        if failed
                    ],
                    "status": "preliminary",
                }
                representative = limits["representativeAudits"] < MAX_REPRESENTATIVE_AUDITS
                progress(result)
                if (passed or representative) and limits["audits"] < MAX_AUDITS:
                    limits["audits"] += 1
                    if not passed:
                        limits["representativeAudits"] += 1
                    try:
                        prospective.audit(cap, work)
                    except ValueError as error:
                        trial["audit"] = {"status": "rejected", "reason": str(error)}
                    else:
                        trial["audit"] = {"status": "passed"}
                        if passed and limits["authored"] < MAX_AUTHORED:
                            limits["authored"] += 1
                            if "baselineAuthored" not in limits:
                                limits["baselineAuthored"] = pilot.evaluate(
                                    tuple(state.placements.values()), limits["groups"]
                                )["authored"]
                            trial["authored"] = {
                                "before": limits["baselineAuthored"],
                                "after": pilot.evaluate(
                                    tuple(prospective.placements.values()), limits["groups"]
                                )["authored"],
                            }
                else:
                    trial["audit"] = {
                        "status": "not audited",
                        "reason": "diagnostic schedule or limit",
                    }
                trial["status"] = "completed"
                progress(result)
            if not result["trials"]:
                result["failure"] = "no support plans generated"
    result["status"] = "completed"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("duck", "mansion"), required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--batch-poses", type=int, default=BATCH_POSES)
    args = parser.parse_args()
    if not 1 <= args.batch_poses <= MAX_BATCH_POSES:
        parser.error("batch-poses must be between 1 and 64")
    root = pilot.ROOT
    a2_run = "03" if args.model == "duck" else "02"
    source = root / f"artifacts/catalog-expansion/milestone-6a3a/a2-{args.model}-{a2_run}"
    source = source / f"{args.model}.json"
    freeze_path = root / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json"
    diagnostic_path = pilot.BASE / "fine-intersections.json"
    raw = json.loads(source.read_text(encoding="utf-8"))
    if raw.get("model") != args.model:
        raise ValueError("A2 model mismatch")
    rows = [r for r in raw["poses"] if r["materialAndProtectionValid"] and not r["originalStream"]]
    if len(rows) != EXPECTED_RECORDS[args.model]:
        raise ValueError("saved feasible count mismatch")
    poses = schedule(rows)
    config = identity(args.model, source, freeze_path, diagnostic_path)
    checkpoint = load_checkpoint(args.checkpoint, config, poses)
    save(args.checkpoint, checkpoint)
    save(args.checkpoint, checkpoint)
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    diagnostics = json.loads(diagnostic_path.read_text(encoding="utf-8"))
    if freeze["cap"] != 2500 or freeze["candidateColour"] != pilot.FROZEN_COLOUR_POLICY:
        raise ValueError("frozen cap or colour policy mismatch")
    _, parts, allowed, historical, groups = pilot.inputs(args.model, freeze, diagnostics)
    work = Work(BUDGETS)
    state = Assembly.build(parts, allowed, frozenset(), freeze["cap"], work, historical=historical)
    verify_saved(rows, state, work)
    frames, _, _ = engine.refresh(state, groups[:3], work)
    limits = {"trials": 0, "audits": 0, "representativeAudits": 0, "authored": 0, "groups": groups}
    completed = 0
    for index, row in enumerate(poses):
        key = str(index)
        if checkpoint["results"].get(key, {}).get("status") == "completed":
            continue
        if completed >= args.batch_poses:
            break

        def progress(result, pose_key=key):
            checkpoint["results"][pose_key] = result
            save(args.checkpoint, checkpoint)

        try:
            result = evaluate_pose(
                state, placement(row), frames, freeze["cap"], work, index, limits, progress
            )
            progress(result)
            completed += 1
        except WorkLimit as error:
            checkpoint["interruptions"].append(
                {"pose": index, "reason": str(error), "work": dict(work.counts)}
            )
            save(args.checkpoint, checkpoint)
            break
    print(
        json.dumps(
            {
                "model": args.model,
                "savedRecords": len(rows),
                "uniquePoses": len(poses),
                "completed": sum(
                    r.get("status") == "completed" for r in checkpoint["results"].values()
                ),
                "incomplete": sum(
                    r.get("status") != "completed" for r in checkpoint["results"].values()
                ),
                "batchCompleted": completed,
                "work": dict(work.counts),
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
