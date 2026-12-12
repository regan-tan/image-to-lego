"""Run one frozen B1 real-model comparison with an explicit candidate stock."""

import argparse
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
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts.run_catalogue_milestone_6ap2_pilot import (
    BASE,
    FROZEN_COLOUR_POLICY,
    ROOT,
    evaluate,
    inputs,
    peak_working_set_bytes,
)

ORIGINAL = ("54200", "3039", "3298")
STOCK = {
    "A": ORIGINAL,
    "B": ORIGINAL + ("93606",),
    "C": ORIGINAL + ("24299", "24307"),
    "D": ORIGINAL + ("93606", "24299", "24307"),
}


def run(
    model: str,
    arm: str,
    output: Path,
    scheduling_mode: str | None = None,
    *,
    support_aware: bool = False,
) -> None:
    ids = STOCK[arm]
    if any(not verified(PART_BY_ID[key], REFINEMENT_COLORS_BY_KEY["black"]) for key in ids):
        raise ValueError("Candidate stock contains an unverified black part")
    output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    if freeze["candidateColour"] != FROZEN_COLOUR_POLICY or freeze["cap"] != 2500:
        raise ValueError("Frozen colour policy or part cap changed")
    baseline, parts, allowed, protection, groups = inputs(model, freeze, diagnostics)
    regions = tuple(
        ((r["seed"][0], r["seed"][1], r["seed"][2] + FOUNDATION_HEIGHT), r["missing"])
        for r in freeze["regions"][model]
    )
    experiment = engine.CandidateExperiment()
    admission = special.Admission(frozenset(ids))
    domains = []
    for seed, missing in regions:
        poses = engine.enumerate_screening_poses(
            seed, missing, admission, "black", special.DEFAULT_LIMITS, Work()
        )
        domains.append(dict(Counter(p.brick_type.part_id for p in poses)))
    manifest = {
        "model": model,
        "arm": arm,
        "candidateIdentities": ids,
        "colourPolicy": freeze["candidateColour"],
        "partCap": freeze["cap"],
        "budgets": asdict(Budgets()),
        "candidateLimits": asdict(special.DEFAULT_LIMITS),
        "candidateExperiment": asdict(experiment),
        "regions": regions,
        "initialEnumeratedDomainByRegion": domains,
        "baseline": baseline,
    }
    if scheduling_mode is not None:
        manifest["schedulingMode"] = scheduling_mode
    if support_aware:
        manifest["supportAware"] = True
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    started = monotonic()
    result = engine.reconstruct(
        parts,
        allowed,
        regions,
        groups[:3],
        freeze["cap"],
        admission=admission,
        historical=protection,
        colour="black",
        candidate_experiment=experiment,
        scheduling_mode=scheduling_mode,
        support_aware=support_aware,
    )
    search_seconds = monotonic() - started
    if result.state is None:
        (output / "incomplete.json").write_text(
            json.dumps(
                {
                    "model": model,
                    "arm": arm,
                    "finalAudit": "not performed: no auditable state",
                    "searchSeconds": search_seconds,
                    "processPeakWorkingSetBytes": peak_working_set_bytes(),
                    "result": result.record(),
                },
                indent=2,
            )
            + "\n"
        )
        raise ValueError(f"No auditable state: {result.stop}")
    started = monotonic()
    audit_work = Work()
    try:
        result.state.audit(freeze["cap"], audit_work)
    except Exception as error:
        (output / "incomplete.json").write_text(
            json.dumps(
                {
                    "model": model,
                    "arm": arm,
                    "finalAudit": "failed",
                    "error": f"{type(error).__name__}: {error}",
                    "searchSeconds": search_seconds,
                    "result": result.record(),
                },
                indent=2,
            )
            + "\n"
        )
        raise
    audit_seconds = monotonic() - started
    planned = Counter(candidate["partId"] for candidate in result.candidates)
    feasible = Counter()
    failures: dict[str, Counter[str]] = {key: Counter() for key in ids}
    for candidate in result.candidates:
        part_id = candidate["partId"]
        feasible[part_id] += candidate.get("mechanicallyEligibleTrials", 0)
        failures[part_id][str(candidate["failure"])] += 1
    record = {
        "model": model,
        "arm": arm,
        "baseline": baseline,
        "screeningPoseLimit": experiment.screening_poses,
        "candidateIdentities": ids,
        "initialEnumeratedDomainByRegion": domains,
        "plannedByIdentity": dict(planned),
        "mechanicallyEligibleTrialsByIdentity": dict(feasible),
        "plannedFailuresByIdentity": {key: dict(value) for key, value in failures.items()},
        "result": result.record(),
        "searchSeconds": search_seconds,
        "finalAuditSeconds": audit_seconds,
        "finalAuditWork": dict(audit_work.counts),
        "finalAudit": "passed",
        "connectedComponents": len(result.state.groups),
        "finalSpecialisedPlacements": [
            engine.pose_record(p) for p in result.placements if p.brick_type.part_id in ids
        ],
        "inventory": dict(Counter(p.brick_type.part_id for p in result.placements)),
        "beforeMetrics": evaluate(parts, groups),
        "afterMetrics": evaluate(result.placements, groups),
        "processPeakWorkingSetBytes": peak_working_set_bytes(),
    }
    if scheduling_mode is not None:
        record["schedulingMode"] = scheduling_mode
    if support_aware:
        record["supportAware"] = True
    (output / "result.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"{model} {arm}: {result.stop}; final audit passed", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("duck", "mansion"))
    parser.add_argument("--arm", required=True, choices=tuple(STOCK))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scheduling-mode", choices=("balanced", "surface"))
    parser.add_argument("--support-aware", action="store_true")
    args = parser.parse_args()
    run(args.model, args.arm, args.output, args.scheduling_mode, support_aware=args.support_aware)


if __name__ == "__main__":
    main()
