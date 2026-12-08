"""Run one frozen M6A.3C model and arm offline into a fresh directory."""

import argparse
import json
from collections import Counter
from pathlib import Path
from time import monotonic

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Work
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts.run_catalogue_milestone_6ap2_pilot import (
    BASE,
    ROOT,
    evaluate,
    inputs,
    peak_working_set_bytes,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("duck", "mansion"))
    parser.add_argument("--arm", required=True, choices=("C0", "C1", "C2"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    baseline, parts, allowed, protection, groups = inputs(args.model, freeze, diagnostics)
    regions = tuple(
        ((r["seed"][0], r["seed"][1], r["seed"][2] + FOUNDATION_HEIGHT), r["missing"])
        for r in freeze["regions"][args.model]
    )
    experiment = engine.CandidateExperiment(
        reuse_geometry=args.arm == "C1", adaptive=args.arm == "C2"
    )
    start = monotonic()
    result = engine.reconstruct(
        parts,
        allowed,
        regions,
        groups[:3],
        freeze["cap"],
        admission=special.Admission(frozenset(special.EXPERIMENTAL_IDS)),
        historical=protection,
        colour="black",
        candidate_experiment=experiment,
    )
    search_seconds = monotonic() - start
    if result.state is None:
        raise ValueError(f"search did not produce an auditable state: {result.stop}")
    start = monotonic()
    audit_work = Work()
    result.state.audit(freeze["cap"], audit_work)
    audit_seconds = monotonic() - start
    failures = Counter(str(candidate["failure"]) for candidate in result.candidates)
    trial_failures = Counter(
        str(failure["reason"])
        for candidate in result.candidates
        for failure in candidate.get("trialFailures", [])
    )
    record = {
        "model": args.model,
        "arm": args.arm,
        "baseline": baseline,
        "screeningPoseLimit": experiment.screening_poses if experiment else 0,
        "result": result.record(),
        "searchSeconds": search_seconds,
        "finalAuditSeconds": audit_seconds,
        "finalAuditWork": dict(audit_work.counts),
        "finalAudit": "passed",
        "candidateFailures": dict(failures),
        "trialFailures": dict(trial_failures),
        "mechanicallyEligibleTrials": sum(
            candidate.get("mechanicallyEligibleTrials", 0) for candidate in result.candidates
        ),
        "finalSpecialisedPlacements": [
            engine.pose_record(p)
            for p in result.placements
            if p.brick_type.part_id in special.EXPERIMENTAL_IDS
        ],
        "inventory": dict(Counter(p.brick_type.part_id for p in result.placements)),
        "beforeMetrics": evaluate(parts, groups),
        "afterMetrics": evaluate(result.placements, groups),
        "processPeakWorkingSetBytes": peak_working_set_bytes(),
    }
    if args.model == "duck" and args.arm == "C1":
        reference_path = (
            ROOT / "artifacts/catalog-expansion/milestone-6a3c/duck-c0-reference-01/result.json"
        )
        reference = json.loads(reference_path.read_text())
        # Normalise tuple-valued transaction fields to their JSON representation.
        comparable = json.loads(json.dumps(record))
        result_keys = (
            "finalPlacements",
            "candidates",
            "transactions",
            "nominalLossSumMmRays",
            "stop",
        )
        record["referenceParity"] = {
            **{key: comparable["result"][key] == reference["result"][key] for key in result_keys},
            **{
                key: comparable[key] == reference[key]
                for key in (
                    "inventory",
                    "finalSpecialisedPlacements",
                    "beforeMetrics",
                    "afterMetrics",
                )
            },
        }
    (args.output / "result.json").write_text(json.dumps(record, indent=2) + "\n")
    if "referenceParity" in record and not all(record["referenceParity"].values()):
        raise ValueError("Duck C0 reference mismatch; see result.json")
    print(f"{args.model} {args.arm}: complete; final audit passed", flush=True)


if __name__ == "__main__":
    main()
