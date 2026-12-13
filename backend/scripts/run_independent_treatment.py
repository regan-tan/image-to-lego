"""Run a matched independent-model arm from a verified frozen baseline."""

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Budgets, Work
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from scripts.replay_independent_baseline import load_baseline
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate, peak_working_set_bytes

ORIGINAL = ("54200", "3039", "3298")
EXPANDED = ORIGINAL + ("93606", "24299", "24307")
ARMS = {"A": (), "B": ORIGINAL, "C": EXPANDED, "D": EXPANDED}


def run(manifest: dict, model: str, arm: str, folder: Path) -> dict:
    expected = {
        "arms": {name: list(ids) for name, ids in ARMS.items()},
        "budgets": asdict(Budgets()),
        "limits": asdict(special.DEFAULT_LIMITS),
        "candidateExperiment": asdict(engine.CandidateExperiment()),
        "candidateColour": "black",
        "partCap": 2500,
        "surfaceArm": "D",
        "supportAware": False,
        "selection": "original nominal",
    }
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise ValueError("matched evaluation contract differs")
    seal_path = Path(manifest["seal"])
    if hashlib.sha256(seal_path.read_bytes()).hexdigest() != manifest["sealSha256"]:
        raise ValueError("baseline seal hash mismatch")
    seal = json.loads(seal_path.read_text(encoding="utf-8-sig"))
    summary, state, regions, groups = load_baseline(seal, model)
    parts = tuple(state.placements.values())
    if arm == "A":
        return {
            "model": model,
            "arm": arm,
            "status": "complete",
            "baseline": summary,
            "audit": "passed",
            "metrics": evaluate(parts, groups),
            "inventory": dict(Counter(p.brick_type.part_id for p in parts)),
        }
    ids = ARMS[arm]
    if any(not verified(PART_BY_ID[key], REFINEMENT_COLORS_BY_KEY["black"]) for key in ids):
        raise ValueError("unverified candidate colour")
    domains = []
    for seed, missing in regions:
        poses = engine.enumerate_screening_poses(
            seed,
            missing,
            special.Admission(frozenset(ids)),
            "black",
            special.DEFAULT_LIMITS,
            Work(),
        )
        domains.append(dict(Counter(p.brick_type.part_id for p in poses)))
    started = monotonic()
    result = engine.reconstruct(
        parts,
        state.allowed,
        regions,
        groups[:3],
        2500,
        admission=special.Admission(frozenset(ids)),
        historical=state.historical,
        colour="black",
        candidate_experiment=engine.CandidateExperiment(),
        scheduling_mode="surface" if arm == "D" else None,
    )
    record = {
        "model": model,
        "arm": arm,
        "baseline": summary,
        "result": result.record(),
        "seconds": monotonic() - started,
        "audit": "not performed",
        "candidateIdentities": ids,
        "schedulingMode": "surface" if arm == "D" else None,
        "initialEnumeratedDomainByRegion": domains,
        "candidates": result.candidates,
        "peakWorkingSetBytes": peak_working_set_bytes(),
    }
    if result.state is None:
        record["status"] = "incomplete"
        return record
    audit_work = Work()
    audit_started = monotonic()
    try:
        result.state.audit(2500, audit_work)
    except Exception as error:
        record.update(status="incomplete", audit="failed", error=f"{type(error).__name__}: {error}")
        return record
    record["auditSeconds"] = monotonic() - audit_started
    record["auditWork"] = dict(audit_work.counts)
    record["connectedComponents"] = len(result.state.groups)
    record["groundedCount"] = len(result.state.grounded)
    (folder / "placements.json").write_text(
        json.dumps([engine.pose_record(p) for p in result.placements], indent=2) + "\n",
        encoding="utf-8",
    )
    record.update(
        status="complete",
        audit="passed",
        metrics=evaluate(result.placements, groups),
        inventory=dict(Counter(p.brick_type.part_id for p in result.placements)),
        selectedSpecialised=[
            engine.pose_record(p) for p in result.placements if p.brick_type.part_id in ids
        ],
    )
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("model")
    parser.add_argument("arm", choices=tuple(ARMS))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        result = run(manifest, args.model, args.arm, args.output)
    except Exception as error:
        result = {
            "model": args.model,
            "arm": args.arm,
            "status": "incomplete",
            "error": f"{type(error).__name__}: {error}",
        }
    (args.output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
