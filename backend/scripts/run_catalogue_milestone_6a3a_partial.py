"""Capture first material failures during the frozen M6A.P2 pilot replay.

This is an incomplete investigation tool, not a replacement for the M6A.3 report.
It records privately and does not change the validator's decisions.
"""

import argparse
import json
from pathlib import Path

from app.conversion import experimental_assembly as assembly
from app.conversion import iterative_reconstruction as engine
from app.conversion.v84_reconstruction import pose_record
from scripts import run_catalogue_milestone_6ap2_pilot as pilot

MAX_FAILURE_CELLS = 100_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("duck", "mansion"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (pilot.ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((pilot.BASE / "fine-intersections.json").read_text())
    records = []
    original = assembly.permissions
    active = False

    def capture(placement, shape, allowed, protected, work, **kwargs):
        try:
            return original(placement, shape, allowed, protected, work, **kwargs)
        except ValueError as error:
            if active and str(error) == "material permission":
                cells = sorted(
                    c for c in shape.coverage if not allowed[c[0] // 4, c[1] // 4, c[2] // 4]
                )
                if len(cells) > MAX_FAILURE_CELLS:
                    raise RuntimeError("diagnostic cell limit exceeded") from error
                historical = kwargs.get("historical")
                records.append(
                    {
                        "placement": pose_record(placement),
                        "colorId": placement.color_id,
                        "cells": [
                            {
                                "micro": c,
                                "coarse": [v // 4 for v in c],
                                "positiveVolume": c in shape.positive_volume,
                                "historicalCavity": historical.contains(c, assembly.Work())
                                if historical
                                else False,
                            }
                            for c in cells
                        ],
                    }
                )
            raise

    original_propose = assembly.Assembly.propose

    def propose(self, removed, added, cap, work, *, independent=True):
        nonlocal active
        active = True
        before = len(records)
        try:
            return original_propose(self, removed, added, cap, work, independent=independent)
        finally:
            active = False
            if len(records) > before:
                repacked = engine.repack(self, added[0], removed, added[0].color)
                rejected = records[-1]["placement"]
                index = next(i for i, p in enumerate(added) if pose_record(p) == rejected)
                records[-1].update(
                    {
                        "primary": pose_record(added[0]),
                        "removedOwners": sorted(removed),
                        "added": [pose_record(p) for p in added],
                        "role": "primary"
                        if index == 0
                        else "retiling"
                        if repacked is not None and index < len(repacked)
                        else "support",
                    }
                )

    assembly.permissions = capture
    assembly.Assembly.propose = propose
    try:
        folder = args.output / args.model
        folder.mkdir()
        output = pilot.run_model(args.model, freeze, diagnostics, folder)
    finally:
        assembly.permissions = original
        assembly.Assembly.propose = original_propose
    baseline = json.loads(
        (pilot.BASE / f"replay-{args.model}-01" / args.model / "A1.json").read_text()
    )
    actual = output["arms"]["A1"]
    fields = ("stop", "nominalLossSumMmRays", "transactions", "candidates", "finalPlacements")
    equivalence = {key: actual["result"][key] == baseline["result"][key] for key in fields}
    equivalence["metrics"] = actual["metrics"] == baseline["metrics"]
    expected = sum(
        t["reason"] == "material permission"
        for c in actual["result"]["candidates"]
        for t in c.get("trialFailures", [])
    )
    if len(records) != expected or not all(equivalence.values()):
        raise RuntimeError(f"replay mismatch: {len(records)=}, {expected=}, {equivalence=}")
    (args.output / "material-failures.json").write_text(
        json.dumps({"equivalence": equivalence, "records": records}, indent=2) + "\n"
    )
    print(args.model, len(records), equivalence, flush=True)


if __name__ == "__main__":
    main()
