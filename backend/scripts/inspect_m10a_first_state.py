"""Recount the frozen S0 first-state screening prefix without reconstructing."""

import argparse
import json
from collections import Counter
from pathlib import Path

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as stock
from app.conversion.experimental_assembly import GeometryCache, Work, permissions
from app.conversion.v83_mechanics import envelope
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts.run_catalogue_milestone_6ap2_pilot import BASE, ROOT, inputs
from scripts.run_catalogue_milestone_9b import STOCK


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("duck", "mansion"))
    parser.add_argument("--s0", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    _, _, allowed, protection, _ = inputs(args.model, freeze, diagnostics)
    s0 = json.loads(args.s0.read_text())
    if any(c["version"] != 0 for c in s0["result"]["candidates"]):
        raise ValueError("S0 includes later-state planning; first-state recount is not exhaustive")
    counts = []
    admission = stock.Admission(frozenset(STOCK["D"]))
    allowance = engine.CandidateExperiment().screening_poses // len(freeze["regions"][args.model])
    for region, row in enumerate(freeze["regions"][args.model]):
        seed = (row["seed"][0], row["seed"][1], row["seed"][2] + FOUNDATION_HEIGHT)
        work = Work()
        poses = engine.enumerate_screening_poses(
            seed, row["missing"], admission, "black", stock.DEFAULT_LIMITS, work
        )
        inspected, passed = Counter(), Counter()
        cache = GeometryCache()
        for placement in poses[:allowance]:
            inspected[placement.brick_type.part_id] += 1
            if any(
                s.start < 0 or s.stop > n
                for s, n in zip(envelope(placement), allowed.shape, strict=True)
            ):
                continue
            shape = cache.get(placement, work)
            try:
                permissions(placement, shape, allowed, frozenset(), work, historical=protection)
            except ValueError:
                continue
            passed[placement.brick_type.part_id] += 1
        assert sum(inspected.values()) == s0["result"]["work"][f"screening poses region {region}"]
        counts.append(
            {"region": region, "inspected": dict(inspected), "permissionPassed": dict(passed)}
        )
    assert (
        sum(sum(r["permissionPassed"].values()) for r in counts)
        == s0["result"]["work"]["screening permission passes"]
    )
    payload = {
        "model": args.model,
        "stateVersion": 0,
        "method": "independent frozen S0 screening-prefix recount",
        "regions": counts,
    }
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
