"""Summarize completed M9B runs and retain incomplete arms explicitly."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Work
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts.run_catalogue_milestone_6ap2_pilot import ROOT


def summarize(folder: Path) -> dict:
    freeze_bytes = (
        ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json"
    ).read_bytes()
    freeze = json.loads(freeze_bytes)
    summary: dict = {
        "freezeSha256": hashlib.sha256(freeze_bytes).hexdigest(),
        "freeze": freeze,
        "controlComparison": {},
        "arms": {},
    }
    for model in ("duck", "mansion"):
        control = json.loads((folder / f"{model}-a/result.json").read_text())
        saved = json.loads(
            (
                ROOT / f"artifacts/catalog-expansion/milestone-6a3b/{model}-b1-01/result.json"
            ).read_text()
        )
        b0name = "duck-b0-reference-01" if model == "duck" else "mansion-b0-01"
        b0 = json.loads(
            (ROOT / f"artifacts/catalog-expansion/milestone-6a3b/{b0name}/result.json").read_text()
        )
        fields = (
            "stop",
            "work",
            "nominalLossSumMmRays",
            "transactions",
            "candidates",
            "finalPlacements",
        )
        comparisons = {key: control["result"][key] == saved["result"][key] for key in fields}
        summary["controlComparison"][model] = {
            "resultFields": comparisons,
            "beforeMatchesB0": control["beforeMetrics"] == b0["afterMetrics"],
            "afterMetrics": control["afterMetrics"] == saved["afterMetrics"],
            "audit": control["finalAudit"] == saved["finalAudit"] == "passed",
        }
        domains = []
        for row in freeze["regions"][model]:
            seed = (row["seed"][0], row["seed"][1], row["seed"][2] + FOUNDATION_HEIGHT)
            poses = engine.enumerate_screening_poses(
                seed,
                row["missing"],
                special.Admission(frozenset(special.EXPERIMENTAL_IDS)),
                "black",
                special.DEFAULT_LIMITS,
                Work(),
            )
            domains.append(dict(Counter(p.brick_type.part_id for p in poses)))
        for arm in "abcd":
            path = folder / f"{model}-{arm}/result.json"
            key = f"{model}-{arm}"
            if not path.exists():
                summary["arms"][key] = {
                    "status": "incomplete",
                    "reason": json.loads((path.parent / "incomplete.json").read_text()),
                    "manifest": str(path.parent / "manifest.json"),
                }
                continue
            raw = path.read_bytes()
            record = json.loads(raw)
            candidates = record["result"]["candidates"]
            ids = record.get("candidateIdentities", list(special.EXPERIMENTAL_IDS))
            loss = record["afterMetrics"]["authored"]["whole"]["meanLossMm"]
            reference = control["afterMetrics"]["authored"]["whole"]["meanLossMm"]
            baseline = control["beforeMetrics"]["authored"]["whole"]["meanLossMm"]
            summary["arms"][key] = {
                "status": "audited" if record["finalAudit"] == "passed" else "failed audit",
                "resultSha256": hashlib.sha256(raw).hexdigest(),
                "candidateIdentities": ids,
                "initialEnumeratedDomainByRegion": record.get(
                    "initialEnumeratedDomainByRegion", domains
                ),
                "plannedByIdentity": dict(Counter(c["partId"] for c in candidates)),
                "mechanicallyEligibleTrialsByIdentity": {
                    part: sum(
                        c.get("mechanicallyEligibleTrials", 0)
                        for c in candidates
                        if c["partId"] == part
                    )
                    for part in ids
                },
                "startingPartCount": control["baseline"]["parts"],
                "finalPartCount": len(record["result"]["finalPlacements"]),
                "acceptedTransactions": len(record["result"]["transactions"]),
                "finalSpecialisedPlacements": record["finalSpecialisedPlacements"],
                "metrics": record["afterMetrics"],
                "deltaVsControlMm": loss - reference,
                "relativeVsControlPercent": (loss / reference - 1) * 100,
                "deltaVsB0Mm": loss - baseline,
                "relativeVsB0Percent": (loss / baseline - 1) * 100,
                "stop": record["result"]["stop"],
                "work": record["result"]["work"],
                "searchSeconds": record["searchSeconds"],
                "finalAuditSeconds": record["finalAuditSeconds"],
                "peakWorkingSetBytes": record["processPeakWorkingSetBytes"],
                "finalAudit": record["finalAudit"],
            }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = summarize(args.folder)
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
