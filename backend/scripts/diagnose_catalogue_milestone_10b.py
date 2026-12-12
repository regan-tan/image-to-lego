"""Replay a small, predeclared first-state sample from the M10A controls."""

import argparse
import json
from itertools import islice
from pathlib import Path

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_qualification as geometry
from app.conversion import specialised_reconstruction as special
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work, WorkLimit
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_mechanics import envelope
from scripts.run_catalogue_milestone_6ap2_pilot import BASE, ROOT, inputs

OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-10b/diagnosis"
REASONS = ("stud clearance", "support unreachable", "cavity protection")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    manifest = {
        "source": "M10A S0",
        "stateVersion": 0,
        "selection": "first two candidate records per reason in run order",
        "reasons": REASONS,
        "maxCandidatesPerModel": 6,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for model in ("duck", "mansion"):
        record = json.loads(
            (ROOT / f"artifacts/catalog-expansion/milestone-10a/{model}-s0/result.json").read_text()
        )
        candidates = record["result"]["candidates"]
        selected = []
        for reason in REASONS:
            selected.extend(
                islice((c for c in candidates if c["version"] == 0 and c["failure"] == reason), 2)
            )
        _, parts, allowed, protection, _ = inputs(model, freeze, diagnostics)
        work = Work()
        state = Assembly.build(
            parts, allowed, frozenset(), freeze["cap"], work, historical=protection
        )
        results = []
        for c in selected:
            p = BrickPlacement(
                PART_BY_ID[c["partId"]], GridPosition(*c["position"]), c["rotation"], "black"
            )
            item = {"candidate": c, "original": [], "alternative": []}
            try:
                removed = state.removed_by(p, work)
                repacked = engine.repack(state, p, removed, "black")
                if repacked is None:
                    item["setupFailure"] = "repack limit"
                    results.append(item)
                    continue
                low = tuple(
                    max(0.0, (v - special.DEFAULT_LIMITS.support_drop) * u)
                    for v, u in zip(
                        (p.position.x, p.position.y, p.position.z), geometry.MM_SCALE, strict=True
                    )
                )
                high = tuple(
                    s.stop * u for s, u in zip(envelope(p), geometry.MM_SCALE, strict=True)
                )
                nearby = state.spatial.query((low, high), work)
                retained = tuple(state.placements[i] for i in nearby if i not in removed)
                plans = special.support_plans(
                    p, retained + repacked[1:], special.DEFAULT_LIMITS, mixed_stock=True
                )
                for support in islice(plans, special.DEFAULT_LIMITS.support_plans):
                    try:
                        state.propose(removed, repacked + support, freeze["cap"], work)
                        item["original"].append("audited feasible")
                    except ValueError as error:
                        item["original"].append(str(error))
                for alternative_removed, added in engine.support_retile(
                    state, p, removed, repacked, set(nearby), work
                ):
                    try:
                        state.propose(alternative_removed, added, freeze["cap"], work)
                        item["alternative"].append(
                            {
                                "outcome": "audited feasible",
                                "extraOwners": sorted(alternative_removed - removed),
                                "added": len(added),
                            }
                        )
                    except ValueError as error:
                        item["alternative"].append({"outcome": str(error)})
            except (ValueError, WorkLimit) as error:
                item["setupFailure"] = str(error)
            results.append(item)
        (output / f"{model}.json").write_text(
            json.dumps({"cases": results, "work": dict(work.counts)}, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
